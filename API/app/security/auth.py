from __future__ import annotations
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from fastapi import Depends, Header,HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt
from jose.exceptions import JWTError, ExpiredSignatureError, JWTClaimsError
from starlette import status
from passlib.context import CryptContext
from ..core.config import settings


_pwd = CryptContext(schemes = ['bcrypt'], deprecated='auto')

def verify_password(plain: str, hashed:str) ->bool:
    return _pwd.verify(plain, hashed)


def hash_password(plain: str)->str:
    return _pwd.hash(plain)

def build_jwt(*,sub:str, tenant_id:str | None, roles:list[str],plan:str)->str:
    """
    Froma con settings.jwt_secret y settings.jwt_alg (HS256 por defecto).
    Si deseas RS256 en emisión, firma con la clave privada en lugar de jwt_secret.

    """

    now = datetime.now(timezone.utc)
    payload:Dict[str, Any] = {
        "sub":sub,
        "tenant_id": tenant_id,
        "roles": roles,
        "plan":plan,
        "aud": settings.jwt_aud,
        "iat": int(now.timestamp()),
        "nbf": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_expires_min)).timestamp()),

    }
    # Nota: para rs256, lo correcto es usar la clave PRIVADA(PEM)
    # Aqui se mantiene 'jwt_secret' para compatibilidad con HS256
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_alg)

# -------------------------------------------------------------------
# NUEVO: Verificación Bearer JWT + match de tenant (x-tenant-id)
# -------------------------------------------------------------------
_bearer = HTTPBearer(auto_error=True)

def _verify_key_and_alg() -> tuple[str, str]:
    """
    Devuelve (key_para_verificar, algoritmo).
    - RS256 -> settings.jwt_public_key (PEM)
    - HS256 -> settings.jwt_secret
    """
    alg = (settings.jwt_alg or "HS256").upper()
    if alg == "RS256":
        if not settings.jwt_public_key:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="server_misconfigured:missing_public_key",
            )
        return settings.jwt_public_key, "RS256"
    elif alg == "HS256":
        if not settings.jwt_secret:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="server_misconfigured:missing_secret",
            )
        return settings.jwt_secret, "HS256"
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"server_misconfigured:unsupported_alg:{alg}",
        )

def _decode_token(token:str)-> Dict[str, Any]:
    key, alg = _verify_key_and_alg()
    try:
        claims = jwt.decode(
            token,
            key,
            algorithms=[alg],
            audience=settings.jwt_aud,
            options={"require_exp": True, "require_aud": True, "require_sub": True},
        )
        return claims
    except ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token_expired")
    except JWTClaimsError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"invalid_claims:{e}")
    except JWTError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"invalid_token:{e}")

async def get_current_claims(
        request: Request,
        credentials: HTTPAuthorizationCredentials = Depends(_bearer),
) -> Dict[str, Any]:
    """
    Extrae y valida el JWT del header Authorization: Bearer <Token>.
    """
    token = credentials.credentials
    claims = _decode_token(token)
    request.state.jwt_claims = claims
    return claims

async def enforce_tenant_match(
        claims: Dict[str, Any] = Depends(get_current_claims),
        x_tenant_id: Optional[str] = Header(default=None, convert_underscores=False),
)-> Dict[str, Any]:
    """
    Exihe header x-tenant-id.
    - Global_admin puede consyltar cualquier tenant (usa el header).
    - otros roles: tenant_id token debe de coincidir con x-tenant-id
    """
    if not x_tenant_id:
        raise HTTPException(status_code=400, detail="missing_x-tenant-id")
    roles = set(claims.get("roles") or [])
    token_tenant = claims.get("tenant_id")

    if "global_admin" in roles:
        return {"claims": claims, "tenant_id":x_tenant_id}
    if  token_tenant != x_tenant_id:
        raise HTTPException(status_code=401, detail="tenant_mismatch")
    return {"claims":claims, "tenant_id":x_tenant_id}


def build_verify_email_token(*, sub: str, email: str, tenant_id: str | None, hours: int = 24) -> str:
    """
    Token firmado de verificación de email (typ=verify_email), válido 'hours' horas.
    """
    now = datetime.now(timezone.utc)
    payload: Dict[str, Any] = {
        "typ": "verify_email",
        "sub": sub,
        "email": email,
        "tenant_id": tenant_id,
        "aud": settings.jwt_aud,
        "iat": int(now.timestamp()),
        "nbf": int(now.timestamp()),
        "exp": int((now + timedelta(hours=hours)).timestamp()),
    }
    key, alg = _verify_key_and_alg()
    return jwt.encode(payload, key, algorithm=alg)

def decode_verify_email_token(token: str) -> Dict[str, Any]:
    """
    Decodifica y valida que el token recibido sea de tipo verify_email.
    Reusa _decode_token para verificar firma, exp, aud, sub.
    """
    claims = _decode_token(token)
    if claims.get("typ") != "verify_email":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid_token_type")
    if not claims.get("email"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid_token_no_email")
    return claims