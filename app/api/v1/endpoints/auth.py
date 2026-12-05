from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, password_hash
from app.db.repositories.usuario_repository import UsuarioRepository
from app.db.session import get_session

router = APIRouter(prefix="/auth", tags=["auth"])


class Login(BaseModel):
    email: EmailStr
    senha: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str


@router.post("/token", response_model=TokenResponse)
async def login(
    req: Login,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TokenResponse:
    rep = UsuarioRepository(session)
    usuario = await rep.find_usuario_by_email(req.email)

    if usuario is None:
        raise HTTPException(
            status_code=401,
            detail="Credenciais inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    is_valid = password_hash.verify(req.senha, usuario.senha_hash)
    if not is_valid:
        raise HTTPException(
            status_code=401,
            detail="Credenciais inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(usuario.email)

    return TokenResponse(access_token=token, token_type="bearer")
