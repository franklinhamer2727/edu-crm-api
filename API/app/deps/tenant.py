from fastapi import Depends, Header, HTTPException, status
from typing import Optional, Dict, Any
from .auth import get_current_user


async def get_tenant_id(
    user: Dict[str, Any] = Depends(get_current_user),
    x_tenant_id: Optional[str] = Header(default=None, convert_underscores=False),
) -> str:
    token_tenant = user.get("tenantId") or user.get("tenant_id")
    if not token_tenant:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="tenantId no presente en el token")
    if x_tenant_id and x_tenant_id != token_tenant:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="x-tenant-id no coincide con token")
    return token_tenant
