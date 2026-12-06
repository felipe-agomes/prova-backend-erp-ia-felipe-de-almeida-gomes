from contextlib import asynccontextmanager

import redis.asyncio as redis
from arq.connections import create_pool
from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.queue import get_redis_settings
from app.db.session import engine

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = redis.from_url(settings.redis_url, decode_responses=True)
    app.state.arq = await create_pool(get_redis_settings())
    try:
        yield
    finally:
        await app.state.arq.aclose()
        await app.state.redis.aclose()
        await engine.dispose()


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.include_router(api_router)
