from contextlib import asynccontextmanager
from fastapi import FastAPI
from ..infrastructure.db.mongo import init_mongo, close_mongo
from ..infrastructure.cache.redis import init_redis, close_redis
from ..services.tenants_service import TenantsService

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_mongo(app)
    await init_redis()
    try:
        yield
    finally:
        await close_redis()
        await close_mongo(app)