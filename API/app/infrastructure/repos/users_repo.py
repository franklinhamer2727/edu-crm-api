from __future__ import annotations
from typing import Any, Dict, Optional
from fastapi import Request
from ..db.mongo import get_db

class UsersRepo:
    def __init__(self, request:Request):
        self.db = get_db(request.app)
        self.col = self.db.users
        self.events = self.db.events


    async def find_by_email(self, *, email: str, tenant_id: str | None) -> Optional[Dict[str, Any]]:
        """
        Busca un usuario por email, restringiendo por tenant
        - global_admin:tenantId=null
        - resto:tenantId== <tenant_id>
        """
        q: Dict[str, Any] = {"email":email}
        q["tenant_id"] = None if tenant_id is None else tenant_id
        return await self.col.find_one(q)
    async def log_login_event(self, *,
                              action: str,
                              tenant_id: str |None,
                              user_id:str |None,
                              meta:Optional[Dict[str, Any]]=None,) ->None:
        """Inserta un evento en la coleccion events"""
        doc = {
            "action": action,
            "tenant_id": tenant_id,
            "userId": user_id,
            "meta":meta or {},
        }
        await self.events.insert_one(doc)
