from typing import Annotated

import redis.asyncio as redis
from arq.connections import ArqRedis
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.db.models import Usuario
from app.db.repositories.usuario_repository import UsuarioRepository
from app.db.session import get_session

bearer = HTTPBearer(auto_error=False)


def get_redis(request: Request) -> redis.Redis:
    return request.app.state.redis


def get_arq(request: Request) -> ArqRedis:
    return request.app.state.arq


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Usuario:
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Credenciais inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    subject = decode_token(credentials.credentials)
    if subject is None:
        raise HTTPException(
            status_code=401,
            detail="Credenciais inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    rep = UsuarioRepository(session)
    usuario = await rep.find_by_email(subject)

    if usuario is None:
        raise HTTPException(
            status_code=401,
            detail="Credenciais inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return usuario
