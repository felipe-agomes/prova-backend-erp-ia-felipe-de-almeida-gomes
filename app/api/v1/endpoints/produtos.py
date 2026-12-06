from datetime import datetime
from decimal import Decimal
from typing import Annotated

import redis.asyncio as redis
from arq.connections import ArqRedis
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_arq, get_current_user, get_redis
from app.core import cache
from app.core.config import get_settings
from app.db.models import Produto
from app.db.repositories.produtos_repository import ProdutosRepository
from app.db.session import get_session

router = APIRouter(prefix="/produtos", tags=["produtos"], dependencies=[Depends(get_current_user)])

ttl = get_settings().cache_ttl_seconds


def _chave_produto(produto_id: int) -> str:
    return f"api:produtos:{produto_id}"


def _validar_nome(nome: str) -> str:
    nome = nome.strip()

    if not nome:
        raise ValueError("nome não pode ser vazio")

    if nome.isdigit():
        raise ValueError("nome não pode ser numérico")

    return nome


class ProdutoCreate(BaseModel):
    nome: str
    preco: Decimal = Field(ge=0)
    quantidade_em_estoque: int = Field(default=0, ge=0)

    @field_validator("nome")
    @classmethod
    def validar_nome(cls, nome: str) -> str:
        return _validar_nome(nome)


class ProdutoUpdate(BaseModel):
    nome: str | None = None
    preco: Decimal | None = Field(default=None, ge=0)
    quantidade_em_estoque: int | None = Field(default=None, ge=0)

    @field_validator("nome")
    @classmethod
    def validar_nome(cls, nome: str | None) -> str | None:
        return None if nome is None else _validar_nome(nome)


class ProdutosResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    data_criacao: datetime
    quantidade_em_estoque: int
    nome: str
    preco: Decimal
    data_atualizacao: datetime


class PaginacaoResponse(BaseModel):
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
) -> PaginacaoResponse:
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

    return PaginacaoResponse(
        itens=itens,
        total=pagina_produtos.total,
        pagina=pagina,
        tamanho=tamanho,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
async def criar_produto(
    dados: ProdutoCreate,
    session: Annotated[AsyncSession, Depends(get_session)],
    arq: Annotated[ArqRedis, Depends(get_arq)],
) -> ProdutosResponse:
    rep = ProdutosRepository(session)
    produto = await rep.create(Produto(**dados.model_dump()))

    await arq.enqueue_job("verificar_estoque_baixo", produto.id)

    return ProdutosResponse.model_validate(produto)


@router.get("/{produto_id}")
async def obter_produto(
    produto_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
    redis_client: Annotated[redis.Redis, Depends(get_redis)],
) -> ProdutosResponse:
    c_produto = await cache.get_json(redis_client, _chave_produto(produto_id))

    if c_produto is not None:
        return ProdutosResponse.model_validate_json(c_produto)

    produto = await ProdutosRepository(session).find_by_id(produto_id)

    if produto is None:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    response = ProdutosResponse.model_validate(produto)
    await cache.set_json(redis_client, _chave_produto(response.id), response.model_dump_json(), ttl=ttl)

    return response


@router.patch("/{produto_id}")
async def atualizar_produto(
    produto_id: int,
    dados: ProdutoUpdate,
    session: Annotated[AsyncSession, Depends(get_session)],
    redis_client: Annotated[redis.Redis, Depends(get_redis)],
    arq: Annotated[ArqRedis, Depends(get_arq)],
) -> ProdutosResponse:
    rep = ProdutosRepository(session)
    produto = await rep.find_by_id(produto_id)

    if produto is None:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    for campo, valor in dados.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(produto, campo, valor)

    produto = await rep.update(produto)
    await cache.delete_json(redis_client, _chave_produto(produto_id))

    if "quantidade_em_estoque" in dados.model_dump(exclude_unset=True):
        await arq.enqueue_job("verificar_estoque_baixo", produto.id)

    return ProdutosResponse.model_validate(produto)


@router.delete("/{produto_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deletar_produto(
    produto_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
    redis_client: Annotated[redis.Redis, Depends(get_redis)],
) -> Response:
    rep = ProdutosRepository(session)
    produto = await rep.find_by_id(produto_id)

    if produto is None:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    await rep.delete(produto)
    await cache.delete_json(redis_client, _chave_produto(produto_id))

    return Response(status_code=status.HTTP_204_NO_CONTENT)
