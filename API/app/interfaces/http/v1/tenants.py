from fastapi import APIRouter, Request, Response, Depends, Header, HTTPException, status
from ....domain.tenant import TenantSignupIn, TenantSignupOut
from ....services.tenants_service import TenantsService
from ....utils.captcha import verify_captcha_or_400
from ....utils.idempotency import idem_get, idem_set, idem_lock
from ....infrastructure.cache.redis import get_redis
from ....security.auth import build_verify_email_token
import logging
log = logging.getLogger("app")

router = APIRouter(prefix="/v1/tenants", tags=["tenants"])

def _svc(req: Request) -> TenantsService:
    return TenantsService(req.app.state.db)

@router.post("/signup", response_model=TenantSignupOut, status_code=status.HTTP_201_CREATED)
async def tenants_signup(
    request: Request,
    payload: TenantSignupIn,
    x_captcha_token: str | None = Header(default=None, alias="X-Captcha-Token"),
    idem_key: str | None = Header(default=None, alias="Idempotency-Key"),
    svc: TenantsService = Depends(_svc),
):
    # 1) Captcha obligatorio

    await verify_captcha_or_400(x_captcha_token)

    # 2) Rate limit simple por IP/email (10/min típico) – usando Redis directamente
    r = await get_redis()
    client_ip = request.client.host if request.client else "unknown"
    rl_key = f"rl:signup:{client_ip}:{payload.admin.email}:{int(__import__('time').time()//60)}"
    cnt = await r.incr(rl_key)
    if cnt == 1:
        await r.expire(rl_key, 65)
    if cnt > 10:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="rate_limited")

    # 3) Idempotencia (24h): si ya existe resultado, devuélvelo
    if not idem_key:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing Idempotency-Key")

    prev = await idem_get("signup", payload.admin.email, idem_key)
    if prev:
        # Devuelve 200/201 según prefieras; aquí 201 por consistencia del flujo
        log.info("[SIGNUP] ingreso a prev")
        return TenantSignupOut(**prev)

    log.info("[SIGNUP] No ingreso a prev")
    await idem_lock("signup", payload.admin.email, idem_key)

    # 4) Ejecutar signup
    log.info("[SIGNUP] Proximo a ingresar a signup")
    result = await svc.signup(payload.model_dump(exclude_unset=True))

    # 5) Guardar resultado idempotente 24h esto es para produccion
    await idem_set("signup", payload.admin.email, idem_key, result)


    return TenantSignupOut(**result)

