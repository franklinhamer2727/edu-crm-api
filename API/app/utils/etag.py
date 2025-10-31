import json, hashlib
from typing import Any

def compute_etag(payload: Any) -> str:
    # Evita inestabilidad: sort_keys=True
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True, default=str).encode("utf-8")
    return hashlib.md5(body).hexdigest()
