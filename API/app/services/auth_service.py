from motor.motor_asyncio import AsyncIOMotorDatabase
from fastapi import HTTPException, status
from bson import ObjectId
from ..security.auth import verify_password, build_jwt, decode_verify_email_token
from datetime import datetime, timezone

class AuthService:
    """
    Implementa exactamente el flujo:
        findOne ->verify bcrypt -> build JWT ->events(login_ok)

    """
    def __init__(self, db:AsyncIOMotorDatabase):
        self.db = db

    async def login(self, *, email:str, password:str, tenant_id:str |None)->str:
        q = {"email": email}
        if tenant_id is not None:
            q["tenantId"] = tenant_id

        user = await self.db["users"].find_one(q, {"passwordHash":1, "roles":1, "plan":1})
        # Si no se enccuentra, permitir que global_admin entre sin tenant
        if not user and tenant_id is not None:
            user = await self.db["users"].find_one(
                {"email":email, "roles": "global_admin"},
                {"passwordHash":1, "roles":1, "plan":1}
            )
        if not user:
            await self._insert_event("login_fail", tenant_id, None, {"email": email})
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

        if not verify_password(password, user["passwordHash"]):
            await self._insert_event("login_fail", tenant_id, None, {"email": email})
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

        sub = str(user.get("_id") or ObjectId())
        roles = user.get("roles",[])
        plan = user.get("plan", "free")

        token = build_jwt(sub=sub, tenant_id=tenant_id, roles=roles, plan=plan)
        await self._insert_event("login_ok", tenant_id, sub, {"email": email, "roles": roles})
        return token

    async def _insert_event(self, action:str, tenant_id:str | None, user_id:str |None, meta:dict |None):
        await self.db["events"].insert_one({
            "action":action,
            "tenantId": tenant_id,
            "userId": user_id,
            "meta":meta or {},
            "createdAt": __import__("datetime").datetime.utcnow(),
        })

    async def verify_email(self, token:str)-> dict:
        try:
            claims = decode_verify_email_token(token)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"invalid_token: {e.__class__.__name__}")

        user_id = claims["sub"]

        email = claims["email"]
        tenant_id = claims.get("tenant_id")
        if not user_id or not tenant_id:
            raise HTTPException(status_code=400, detail="token_missing_sub_or_tenant")
        try:
            uid = ObjectId(user_id)
        except Exception:
            # si guardaste sub como string no-ObjectId, úsalo tal cual
            uid = user_id

        user = await self.db["users"].find_one(
            {"_id":uid, "email":email},
            {"_id":1, "email":1, "tenantId":1}

        )

        if not user:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="user_not_found_for_token")
            # 3) Idempotencia de la verificación
        if user.get("emailVerified") and user.get("status") == "active":
            # ya verificado: refleja estado actual del tenant
            ten = await self.db["tenants"].find_one({"tenantId": tenant_id}, {"status": 1})
            return {"emailVerified": True, "tenantStatus": ten.get("status") if ten else None}
        now = datetime.now(timezone.utc)
        res_user = await self.db["users"].update_one(
            {"_id": uid, "tenantId": tenant_id},
            {"$set": {"emailVerified": True, "status": "active", "verifyEmail.usedAt": now}}
        )

        if res_user.matched_count == 0:
            raise HTTPException(status_code=500, detail="user_update_failed")

            # 5) (Opcional) Activar tenant si estaba pendiente
        ten = await self.db["tenants"].find_one({"tenantId": tenant_id}, {"status": 1})
        tenant_status = ten.get("status") if ten else None

        if tenant_status and tenant_status != "active":
            upd = await self.db["tenants"].update_one(
                {"tenantId": tenant_id, "status": {"$ne": "active"}},
                {"$set": {"status": "active"}}
            )
            if upd.modified_count:
                tenant_status = "active"  # recién activado
            else:
                # pudo ya estar activo por otra acción
                ten = await self.db["tenants"].find_one({"tenantId": tenant_id}, {"status": 1})
                tenant_status = ten.get("status") if ten else None

        return {"emailVerified": True, "tenantStatus": tenant_status}




















