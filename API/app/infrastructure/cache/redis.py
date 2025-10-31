from __future__ import annotations
import json
import time
from typing import Any, Optional, Tuple, AsyncIterator
from redis.asyncio import Redis
from ...core.config import settings


_redis:Optional[Redis]=None


async def init_redis() -> None:
    """Llamado en lifespan.start:crea una unica conexion global"""
    global _redis
    if _redis is None:
        _redis = Redis.from_url(settings.redis_url, decode_responses=True)
        #Opcional: validar conectividad
        #await _redis.ping()

async def close_redis() ->None:
    """Llamadp en lifespan.stop:cierra la conexion global"""
    global _redis
    if _redis is not None:
        await _redis.close()
        _redis = None


async def get_redis() -> Redis:
    """
    Devuelve la conexión global; si no existe, la crea.
    """
    global _redis
    if _redis is None:
        await init_redis()
    return _redis  # type: ignore

#-------------------------
# Rate Limit helpers
#-------------------------
async def incr_minute_bucket(r: Redis, key: str, max_per_minute: int) -> Tuple[int, int]:
    """
    INCR + TTL alineado al minuto.
    Devuelve (count_actual, ttl_restante_segundos
    """
    count =await r.incr(key)
    if count ==1:
        now = int(time.time())
        ttl = 60- (now%60)
        await r.expire(key, ttl)
    ttl_left = await r.ttl(key)
    return count, max(0,ttl_left)


async def cache_get_json(r:Redis, key:str)->Optional[dict]:
    raw = await r.get(key)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None

async def cache_set_json(r:Redis, key:str, obj:Any, ttl:int =60)->None:
    # Separadores comṕactos para ETag estable
    await r.set(key, json.dumps(obj, separators=(",", ":")), ex=ttl)


async def _scan_iter(r:Redis, pattern:str, count:int=200) -> AsyncIterator[str]:
    """
    Iterador asíncrono sobre SCAN para evitar bloquear Redis (mejor que KEYS *).
    """
    cursor ="0"
    while True:
        cursor, keys = await r.scan(cursor=cursor, match=pattern, count=count)
        for k in keys:
            yield k
        if cursor =="0":
            break
async def cache_del_prefix(r:Redis, prefix:str)->int:
    """
    Elimina todas las claves que empiezan con prefix (p. ej. 'cache:TEN-000001:/v1/students').
    Devuelve cuántas eliminó.
    """
    deleted = 0
    async for key in _scan_iter(r, f"{prefix}*"):
        deleted += await r.deleted(key)
    return deleted

async def del_pattern(pattern: str) -> int:
    """
    Elimina claves por patrón usando SCAN. Retorna cuántas eliminó.
    """
    r = await get_redis()
    deleted = 0
    async for k in r.scan_iter(match=pattern):
        await r.delete(k)
        deleted += 1
    return deleted