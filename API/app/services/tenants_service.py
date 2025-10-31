from typing import Dict, Any
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from ..infrastructure.repos.tenants_repo import TenantsRepo
from ..security.auth import hash_password,build_verify_email_token
from ..infrastructure.mail.sendgrid_mailer import send_email_sendgrid, build_verify_link
import logging
log = logging.getLogger("app")


class TenantsService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.repo = TenantsRepo(db)

    async def ensure_indexes(self):
        await self.repo.ensure_indexes()

    async def signup(self, payload: Dict[str, Any]) -> Dict[str, str]:
        # Validaciones extra de negocio (si aplica) se hacen en Pydantic + aquí si necesitas.
        slug = payload["slug"]
        admin = payload["admin"]
        email = admin["email"]

        # Generar tenantId secuencial
        tenant_id = await self.repo.next_tenant_id()
        log.info("[SIGNUP] antes de insertar tenant_doc")

        # Insert tenant
        tenant_doc = {
            "tenantId": tenant_id,
            "name": payload["name"],
            "legalName": payload.get("legalName"),
            "slug": slug,
            "country": payload["country"],
            "tz": payload["tz"],
            "plan": payload.get("plan", "free"),
            "billingEmail": payload.get("billingEmail"),
            "allowedDomains": payload.get("allowedDomains") or [],
            "settings": payload.get("settings") or {},
            "status": "pending_verification",
            "createdBy": None,  # se setea tras crear admin
        }
        try:
            await self.repo.insert_tenant(tenant_doc)
        except Exception as e:
            if "E11000" in str(e):
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="slug ya existe")
            raise

        # Insert admin user (roles: tenant_admin)
        log.info("[SIGNUP]# Insert admin user (roles: tenant_admin)")
        pw_hash = hash_password(admin["password"])
        user_doc = {
            "tenantId": tenant_id,
            "email": email,
            "passwordHash": pw_hash,
            "fullName": admin["fullName"],
            "phone": admin.get("phone"),
            "roles": ["tenant_admin"],
            "plan": tenant_doc["plan"],
            "emailVerified": False,
            "mfa": {"type": admin.get("mfaPreference") or "none", "enabled": False},
            "status": "pending_verification",
        }
        try:
            admin_user_id = await self.repo.insert_admin_user(user_doc)
        except Exception as e:
            if "E11000" in str(e):
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="admin email ya existe en otro tenant")
            raise

        # (Opcional) actualizar createdBy del tenant
        await self.repo.db["tenants"].update_one({"tenantId": tenant_id}, {"$set": {"createdBy": admin_user_id}})

        # 🔔 Enviar email con TOKEN (JWT) y LINK al frontend
        try:
            log.info("[SIGNUP] antes de build_verify_email_token")
            verify_token = build_verify_email_token(
                sub=admin_user_id,
                email=email,
                tenant_id=tenant_id,
                hours=24,  # caducidad del token
            )
            log.info(f"[SIGNUP] mostrando el token{verify_token}")
            link = build_verify_link(verify_token, tenant_id)
            log.info("[SIGNUP] después de build_verify_email_token")

            subject = f"Verifica tu correo - {tenant_doc['name']}"
            html = f"""
                    <div style="font-family:Arial,sans-serif;max-width:520px;margin:auto">
                      <h2>Verifica tu correo</h2>
                      <p>Hola <b>{admin.get('fullName') or ''}</b>, gracias por registrarte en <b>{tenant_doc['name']}</b>.</p>
                      <p>Puedes completar la verificación haciendo clic en este enlace:</p>
                      <p><a href="{link}">{link}</a></p>
                      <p>Este enlace expira en 24 horas.</p>
                    </div>
                    """
            # (Opcional) Añade también el token en texto plano por si el usuario prefiere copiar/pegar
            text = f"Verifica tu correo:\n{link}\n\nToken (opcional para apps móviles):\n{verify_token}"

            ok = send_email_sendgrid(email, subject, html, text_body=text)
            log.info(f"[SIGNUP] después de send_email_sendgrid ok={ok}")

            if not ok:
                # durante pruebas, no lo silencies
                raise HTTPException(status_code=500, detail="Fallo enviando correo (ver logs)")

        except Exception:
            # No romper el flujo si falla el envío: el tenant queda pending_verification
            pass

        return {"tenantId": tenant_id, "adminUserId": admin_user_id, "status": "pending_verification"}
