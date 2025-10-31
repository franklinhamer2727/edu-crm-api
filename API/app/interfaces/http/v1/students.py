from fastapi import APIRouter, Depends, Request, Response, status
from typing import Optional
import json

from ....deps.auth import get_current_user
from ....deps.tenant import get_tenant_id
from ....deps.ratelimit import rate_limit_guard  # ⬅️ usa tu guard basado en incr_minute_bucket
from ....domain.student import StudentIn, StudentOut, StudentUpdate, StudentsListOut
from ....services.students_service import StudentsService
from ....utils.pagination import clamp_limit, decode_cursor
from ....utils.etag import compute_etag
from ....infrastructure.cache.redis import get_redis
from ....infrastructure.cache.redis import del_pattern as redis_del_pattern

router = APIRouter(prefix="/v1/students", tags=["students"])

def _svc(req: Request) -> StudentsService:
    return StudentsService(req.app.state.db)

def _cache_key_list(tenant_id: str, path: str, qs: str) -> str:
    return f"cache:{tenant_id}:{path}:{qs}"

async def _del_pattern(redis, pattern: str):
    # Invalida entradas de caché con SCAN + DEL
    async for key in redis.scan_iter(match=pattern):
        await redis.delete(key)

@router.post("", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
async def create_student(
    payload: StudentIn,
    request: Request,
    _user = Depends(get_current_user),
    tenant_id: str = Depends(get_tenant_id),
    svc: StudentsService = Depends(_svc),
):
    # Rate limit por tenant+path+minuto usando tu guard
    await rate_limit_guard(request, tenant_id)

    doc = await svc.create(tenant_id, payload.model_dump(exclude_unset=True))

    await redis_del_pattern(f"cache:{tenant_id}:{router.prefix}*")
    return doc

@router.get("", response_model=StudentsListOut)
async def list_students(
    request: Request,
    response: Response,
    limit: int = 50,
    cursor: Optional[str] = None,
    _user = Depends(get_current_user),
    tenant_id: str = Depends(get_tenant_id),
    svc: StudentsService = Depends(_svc),
):
    # Rate limit
    await rate_limit_guard(request, tenant_id)

    limit = clamp_limit(limit, 1, 100)
    cursor_oid = decode_cursor(cursor)

    # Cache por tenant + path + querystring
    qs = f"limit={limit}&cursor={cursor or ''}"
    cache_key = _cache_key_list(tenant_id, request.url.path, qs)
    etag_header = request.headers.get("If-None-Match")

    redis = await get_redis()
    cached = await redis.get(cache_key)
    if cached is not None:
        # Cargar a objeto para calcular el mismo ETag que en el MISS
        obj = json.loads(cached)
        etag = compute_etag(obj)  # ✅ ETag consistente (siempre sobre objeto)
        if etag_header and etag_header == etag:
            response.status_code = status.HTTP_304_NOT_MODIFIED
            return
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "public, max-age=60"
        return obj

    # MISS → consulta Mongo con cursor por _id descendente
    result = await svc.list(tenant_id, limit, cursor_oid)

    # ETag sobre el objeto (no string)
    etag = compute_etag(result)
    if etag_header and etag_header == etag:
        response.status_code = status.HTTP_304_NOT_MODIFIED
        return
    response.headers["ETag"] = etag
    response.headers["Cache-Control"] = "public, max-age=60"

    # Cachear como string, pero ETag se calculó sobre el objeto
    await redis.setex(cache_key, 60, json.dumps(result, separators=(",", ":"), default=str))
    return result

@router.get("/{student_id}", response_model=StudentOut)
async def get_student(
    student_id: str,
    request: Request,
    _user = Depends(get_current_user),
    tenant_id: str = Depends(get_tenant_id),
    svc: StudentsService = Depends(_svc),
):
    await rate_limit_guard(request, tenant_id)
    return await svc.get(tenant_id, student_id)

@router.put("/{student_id}", response_model=StudentOut)
async def update_student(
    student_id: str,
    payload: StudentUpdate,
    request: Request,
    _user = Depends(get_current_user),
    tenant_id: str = Depends(get_tenant_id),
    svc: StudentsService = Depends(_svc),
):
    await rate_limit_guard(request, tenant_id)

    doc = await svc.update(tenant_id, student_id, payload.model_dump(exclude_unset=True))

    # Invalida caché de listados para este tenant
    await redis_del_pattern(f"cache:{tenant_id}:{router.prefix}*")
    return doc

@router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_student(
    student_id: str,
    request: Request,
    _user = Depends(get_current_user),
    tenant_id: str = Depends(get_tenant_id),
    svc: StudentsService = Depends(_svc),
):
    await rate_limit_guard(request, tenant_id)

    await svc.delete(tenant_id, student_id)

    # Invalida caché de listados para este tenant
    await redis_del_pattern(f"cache:{tenant_id}:{router.prefix}*")
    return None