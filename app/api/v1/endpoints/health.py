from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.core.database import engine

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
async def health() -> JSONResponse:
    return JSONResponse({"status": "ok"})


@router.get("/live")
async def live() -> JSONResponse:
    return JSONResponse(content={"status": "ok"})


@router.get("/ready")
async def ready(request: Request) -> JSONResponse:
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        await request.app.state.redis.ping()
    except Exception:
        return JSONResponse(status_code=503, content={"status": "unavailable"})

    return JSONResponse(content={"status": "ok"})
