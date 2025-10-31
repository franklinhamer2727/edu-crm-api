from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorCollection
from fastapi import FastAPI
from ...core.config  import settings



_client: AsyncIOMotorClient | None = None
async def init_mongo(app:FastAPI):
    global _client
    _client = AsyncIOMotorClient(settings.mongo_uri)
    app.state.db = _client[settings.mongo_db]

async def get_db(app: FastAPI):
    return app.state.db

async def close_mongo(app: FastAPI):
    global _client

    if _client:
        _client.close()
        _client = None

