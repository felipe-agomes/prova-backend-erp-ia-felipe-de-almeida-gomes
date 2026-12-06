from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.agente.parser import Intencao, interpretar
from app.api.deps import get_current_user
from app.db.repositories.produtos_repository import PaginaProdutos, ProdutosRepository
from app.db.session import get_session

router = APIRouter(prefix="/agente", tags=["agente"], dependencies=[Depends(get_current_user)])


class Pergunta(BaseModel):
    pergunta: str = Field(min_length=1)


class InterpretacaoResponse(BaseModel):
    campo: str
    operador: str
    valor: int


class ProdutoResumo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    preco: Decimal
    quantidade_em_estoque: int


class RespostaAgente(BaseModel):
    pergunta: str
    interpretacao: InterpretacaoResponse
    total: int
    produtos: list[ProdutoResumo]


async def _buscar(intencao: Intencao, session: AsyncSession) -> PaginaProdutos:
    rep = ProdutosRepository(session)

    if intencao.operador == "<":
        return await rep.listar(tamanho=100, estoque_max=intencao.valor - 1)

    if intencao.operador == "<=":
        return await rep.listar(tamanho=100, estoque_max=intencao.valor)

    if intencao.operador == ">":
        return await rep.listar(tamanho=100, estoque_min=intencao.valor + 1)

    if intencao.operador == ">=":
        return await rep.listar(tamanho=100, estoque_min=intencao.valor)

    return await rep.listar(
        tamanho=100,
        estoque_min=intencao.valor,
        estoque_max=intencao.valor,
    )


@router.post("/perguntar")
async def perguntar(
    dados: Pergunta,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> RespostaAgente:
    intencao = interpretar(dados.pergunta)

    if intencao is None:
        raise HTTPException(
            status_code=422,
            detail=(
                "Não entendi a pergunta. Exemplos: "
                "'estoque abaixo de 10', 'estoque acima de 20', 'estoque baixo'."
            ),
        )

    pagina = await _buscar(intencao, session)

    return RespostaAgente(
        pergunta=dados.pergunta,
        interpretacao=InterpretacaoResponse(
            campo=intencao.campo,
            operador=intencao.operador,
            valor=intencao.valor,
        ),
        total=pagina.total,
        produtos=[ProdutoResumo.model_validate(produto) for produto in pagina.itens],
    )
