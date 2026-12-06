import asyncio
from typing import Annotated, Any

from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.integrations.mock_services import cliente_service, estoque_service, financeiro_service
from app.integrations.resiliencia import com_resiliencia

router = APIRouter(prefix="/agregacao", tags=["agregacao"])


class FonteResponse(BaseModel):
    ok: bool
    dados: dict[str, Any] | None = None
    erro: str | None = None


class VisaoResponse(BaseModel):
    produto_id: int
    completo: bool
    fontes: dict[str, FonteResponse]


@router.get("/produtos/{produto_id}/visao")
async def visao_produto(
    produto_id: int,
    simular_falha: Annotated[str | None, Query()] = None,
) -> VisaoResponse:
    falhas = {item.strip() for item in (simular_falha or "").split(",") if item.strip()}

    fontes = {
        "estoque": lambda: estoque_service(produto_id, "estoque" in falhas),
        "financeiro": lambda: financeiro_service(produto_id, "financeiro" in falhas),
        "cliente": lambda: cliente_service(produto_id, "cliente" in falhas),
    }

    resultados = await asyncio.gather(*(com_resiliencia(chamada) for chamada in fontes.values()))

    return VisaoResponse(
        produto_id=produto_id,
        completo=all(resultado["ok"] for resultado in resultados),
        fontes={
            nome: FonteResponse.model_validate(resultado) for nome, resultado in zip(fontes, resultados, strict=True)
        },
    )
