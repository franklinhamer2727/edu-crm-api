import json
from typing import Optional
from ..infrastructure.cache.redis import get_redis

# Guarda / lee resultado por 24h (86400s)
IDEM_TTL = 86400

async def idem_get(kind: str, email: str, key: str) -> Optional[dict]:
    r = await get_redis()
    v = await r.get(f"idem:{kind}:{email}:{key}")
    return json.loads(v) if v else None

async def idem_set(kind: str, email: str, key: str, value: dict) -> None:
    r = await get_redis()
    await r.setex(f"idem:{kind}:{email}:{key}", IDEM_TTL, json.dumps(value, separators=(",", ":"), default=str))

# Lock inicial para evitar carreras
async def idem_lock(kind: str, email: str, key: str) -> bool:
    r = await get_redis()
    return await r.setnx(f"idem:{kind}:{email}:{key}:lock", "LOCK") and await r.expire(f"idem:{kind}:{email}:{key}:lock", IDEM_TTL)
