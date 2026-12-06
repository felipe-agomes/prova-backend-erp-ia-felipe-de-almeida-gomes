from fastapi import APIRouter

from app.api.v1.endpoints import agregacao, auth, health, produtos

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(agregacao.router)
api_router.include_router(produtos.router)
