from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.models import Produto
from app.db.repositories.produtos_repository import ProdutosRepository
from app.db.session import get_session

router = APIRouter(prefix="/produtos", tags=["produtos"], dependencies=[Depends(get_current_user)])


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
) -> ProdutosResponse:
    rep = ProdutosRepository(session)
    produto = await rep.create(Produto(**dados.model_dump()))

    return ProdutosResponse.model_validate(produto)


@router.get("/{produto_id}")
async def obter_produto(
    produto_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProdutosResponse:
    produto = await ProdutosRepository(session).find_by_id(produto_id)

    if produto is None:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    return ProdutosResponse.model_validate(produto)


@router.patch("/{produto_id}")
async def atualizar_produto(
    produto_id: int,
    dados: ProdutoUpdate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProdutosResponse:
    rep = ProdutosRepository(session)
    produto = await rep.find_by_id(produto_id)

    if produto is None:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    for campo, valor in dados.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(produto, campo, valor)

    produto = await rep.update(produto)

    return ProdutosResponse.model_validate(produto)


@router.delete("/{produto_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deletar_produto(
    produto_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    rep = ProdutosRepository(session)
    produto = await rep.find_by_id(produto_id)

    if produto is None:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    await rep.delete(produto)

    return Response(status_code=status.HTTP_204_NO_CONTENT)
