from typing import Optional
from bson import ObjectId

def decode_cursor(cursor:Optional[str])->Optional[ObjectId]:
    if not cursor:
        return None
    try:
        return ObjectId(cursor)
    except Exception:

        return None

def encode_cursor(oid: Optional[ObjectId])->Optional[str]:
    return str(oid) if oid else None

def clamp_limit(limit: int, min_v: int = 1, max_v: int = 100) -> int:
    try:
        n = int(limit)
    except Exception:
        return 20
    return max(min_v, min(max_v, n))