from fastapi import APIRouter, Depends, Request
from ....domain.user import LoginIn
from ....domain.common import TokenOut, VerifyEmailIn, VerifyEmailOut
from ....services.auth_service import AuthService
from ....security.auth import decode_verify_email_token
from ....deps.auth import get_current_user



router = APIRouter(prefix="/v1/auth", tags=["auth"]) # Contenedor de endpoints(rutas) de FastAPI
#El prefijo todo endpoint declarado en este router qyedara colgado bajo esa ruta base Ej.: @router.post("/login") → POST /v1/auth/login

def _svc(request: Request)->AuthService:
    return AuthService(request.app.state.db)


@router.post("/login", response_model=TokenOut)
async def login(payload:LoginIn, svc:AuthService = Depends(_svc)):
    access_token = await svc.login(email=payload.email, password=payload.password, tenant_id=payload.tenantId)
    return   TokenOut(access_token=access_token)

@router.get("/me")
async def me(user=Depends(get_current_user)):
    return user

@router.post("/verify-email",response_model=VerifyEmailOut)
async def verify_email(payload:VerifyEmailIn, svc: AuthService=Depends(_svc)):
    """
    Verifica email con token firmado:
    - Users:emailVerified=True, active=***REMOVED***, status=active
    - tenants_ status=active si estaba pendiente
    """
    result= await svc.verify_email(payload.token)
    return VerifyEmailOut(**result)