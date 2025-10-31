from typing import Optional, Dict, Any, Tuple, List
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from datetime import datetime

COLL = "students"

def _now():
    return datetime.utcnow()

class StudentsRepo:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.col = db[COLL]

    async def ensure_indexes(self):
        await self.col.create_index([("tenantId", 1), ("email", 1)], unique=True, name="uniq_tenant_email")
        await self.col.create_index([("tenantId", 1), ("status", 1), ("_id", -1)], name="by_tenant_status_id_desc")

    async def insert(self, tenant_id: str, data: Dict[str, Any]) -> str:
        now = _now()
        doc = {
            "tenantId": tenant_id,
            "firstName": data["firstName"],
            "lastName": data["lastName"],
            "email": data["email"],
            "phone": data.get("phone"),
            "status": data.get("status", "active"),
            "createdAt": now,
            "updatedAt": now,
        }
        res = await self.col.insert_one(doc)
        return str(res.inserted_id)

    async def get(self, tenant_id: str, id_: str) -> Optional[Dict[str, Any]]:
        doc = await self.col.find_one({"_id": ObjectId(id_), "tenantId": tenant_id, "status": {"$ne": "deleted"}})
        return doc

    async def list_cursor(self, tenant_id: str, limit: int, cursor_oid: Optional[ObjectId]) -> Tuple[List[Dict[str, Any]], Optional[ObjectId]]:
        flt: Dict[str, Any] = {"tenantId": tenant_id, "status": {"$ne": "deleted"}}
        if cursor_oid:
            flt["_id"] = {"$lt": cursor_oid}  # paginar hacia atrás por _id
        cur = self.col.find(flt).sort([("_id", -1)]).limit(limit)
        items = [doc async for doc in cur]
        next_cursor = items[-1]["_id"] if items else None
        return items, next_cursor

    async def update(self, tenant_id: str, id_: str, patch: Dict[str, Any]) -> bool:
        patch["updatedAt"] = _now()
        res = await self.col.update_one(
            {"_id": ObjectId(id_), "tenantId": tenant_id, "status": {"$ne": "deleted"}},
            {"$set": patch}
        )
        return res.matched_count == 1

    async def soft_delete(self, tenant_id: str, id_: str) -> bool:
        res = await self.col.update_one(
            {"_id": ObjectId(id_), "tenantId": tenant_id},
            {"$set": {"status": "deleted", "updatedAt": _now()}}
        )
        return res.matched_count == 1
