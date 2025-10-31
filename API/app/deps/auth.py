from fastapi import Depends, HTTPException, Request, status
from  jose import jwt, JWTError
from ..core.config import settings
from ..domain.common import TokenOut


def _bearer_from_header(request:Request) ->str:
    auth = request.headers.get("Authorization","")
    if not auth.startswith("Bearer"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing beader token")
    return auth.split(" ",1)[1]


async def get_current_user(request: Request, token: str = Depends(_bearer_from_header)):
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_alg], audience=settings.jwt_aud)
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    sub = payload.get("sub")
    if not sub:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token (sub)")

    return {
        "id": sub,
        "tenantId": payload.get("tenant_id"),
        "roles": payload.get("roles", []),
        "plan": payload.get("plan"),
    }