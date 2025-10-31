from typing import Dict, Any, Optional
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from ..infrastructure.repos.students_repo import StudentsRepo
from bson import ObjectId

class StudentsService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.repo = StudentsRepo(db)

    async def ensure_indexes(self):
        await self.repo.ensure_indexes()

    async def create(self, tenant_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            new_id = await self.repo.insert(tenant_id, data)
        except Exception as e:
            if "E11000" in str(e):
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email ya existe en este tenant")
            raise
        doc = await self.repo.get(tenant_id, new_id)
        doc["_id"] = str(doc["_id"])
        return doc

    async def get(self, tenant_id: str, id_: str) -> Dict[str, Any]:
        doc = await self.repo.get(tenant_id, id_)
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student no encontrado")
        doc["_id"] = str(doc["_id"])
        return doc

    async def list(self, tenant_id: str, limit: int, cursor_oid: Optional[ObjectId]):
        items, next_oid = await self.repo.list_cursor(tenant_id, limit, cursor_oid)
        for it in items:
            it["_id"] = str(it["_id"])
        return {
            "items": items,
            "nextCursor": str(next_oid) if next_oid else None,
            "limit": limit
        }

    async def update(self, tenant_id: str, id_: str, patch: Dict[str, Any]) -> Dict[str, Any]:
        ok = await self.repo.update(tenant_id, id_, patch)
        if not ok:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student no encontrado")
        return await self.get(tenant_id, id_)

    async def delete(self, tenant_id: str, id_: str) -> None:
        ok = await self.repo.soft_delete(tenant_id, id_)
        if not ok:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student no encontrado")
