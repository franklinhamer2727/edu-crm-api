from __future__ import annotations
import time
from fastapi import Depends, Request, HTTPException
from starlette import status

from ..infrastructure.cache.redis import get_redis, incr_minute_bucket
from ..core.config import settings

async def rate_limit_guard(request: Request, tenant_id:str):
    """
    Rate limit por (tenant_id + path + minuto ) usando Redis
    Lanza 429 con Retry-After si se excede RATE_LIMIT_RPM.
    """
    r = await get_redis()
    path =request.url.path
    minute_key = int(time.time()//60)
    key = f"rl:{tenant_id}:{path}:{minute_key}"
    count, ttl_left = await incr_minute_bucket(r, key, settings.rate_limit_rpm)

    if count >settings.rate_limit_rpm:
        # Header estándar: Retry-After
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="rate_limited",
            headers={"Retry-After":str(ttl_left or 60)}
        )
