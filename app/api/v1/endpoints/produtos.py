from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.repositories.produtos_repository import ProdutosRepository
from app.db.session import get_session

router = APIRouter(prefix="/produtos", tags=["produtos"], dependencies=[Depends(get_current_user)])


class ProdutosResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    data_criacao: datetime
    quantidade_em_estoque: int
    nome: str
    preco: Decimal
    data_atualizacao: datetime


class PaginationResponse(BaseModel):
    itens: list[ProdutosResponse]
    total: int
    pagina: int
    tamanho: int


@router.get("")
async def get_produtos(
    session: Annotated[AsyncSession, Depends(get_session)],
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho: Annotated[int, Query(ge=1, le=100)] = 10,
    nome: Annotated[str | None, Query()] = None,
    preco_min: Annotated[Decimal | None, Query(ge=0)] = None,
    preco_max: Annotated[Decimal | None, Query(ge=0)] = None,
    estoque_min: Annotated[int | None, Query(ge=0)] = None,
    estoque_max: Annotated[int | None, Query(ge=0)] = None,
) -> PaginationResponse:
    if preco_min is not None and preco_max is not None and preco_min > preco_max:
        raise HTTPException(status_code=422, detail="preco_min não pode ser maior que preco_max")

    if estoque_min is not None and estoque_max is not None and estoque_min > estoque_max:
        raise HTTPException(status_code=422, detail="estoque_min não pode ser maior que estoque_max")

    rep = ProdutosRepository(session)
    pagina_produtos = await rep.listar(
        pagina=pagina,
        tamanho=tamanho,
        nome=nome,
        preco_min=preco_min,
        preco_max=preco_max,
        estoque_min=estoque_min,
        estoque_max=estoque_max,
    )

    itens = [ProdutosResponse.model_validate(item) for item in pagina_produtos.itens]

    return PaginationResponse(
        itens=itens,
        total=pagina_produtos.total,
        pagina=pagina,
        tamanho=tamanho,
    )
