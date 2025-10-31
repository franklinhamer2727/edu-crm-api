from typing import Optional, Dict, Any, Tuple
from motor.motor_asyncio import AsyncIOMotorDatabase
from datetime import datetime
from bson import ObjectId
from pymongo import ReturnDocument

TENANTS = "tenants"
USERS = "users"
SEQ = "seq"

def now(): return datetime.utcnow()

class TenantsRepo:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.tenants = db[TENANTS]
        self.users = db[USERS]
        self.seq = db[SEQ]

    async def ensure_indexes(self):
        await self.tenants.create_index("slug", unique=True, name="uniq_slug")
        await self.tenants.create_index("tenantId", unique=True, name="uniq_tenantId")
        await self.users.create_index([("tenantId", 1), ("email", 1)], unique=True, name="uniq_user_tenant_email")

    async def next_tenant_id(self) -> str:
        doc = await self.seq.find_one_and_update(
            {"_id": "tenantId"},
            {"$inc": {"value": 1}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        n = int(doc.get("value", 1))
        return f"TEN-{n:06d}"

    async def insert_tenant(self, t: Dict[str, Any]) -> str:
        t["createdAt"] = now()
        res = await self.tenants.insert_one(t)
        return str(res.inserted_id)

    async def insert_admin_user(self, u: Dict[str, Any]) -> str:
        u["createdAt"] = now()
        res = await self.users.insert_one(u)
        return str(res.inserted_id)
