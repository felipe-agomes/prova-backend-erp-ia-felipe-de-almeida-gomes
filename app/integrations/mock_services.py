import asyncio
from typing import Any


async def estoque_service(produto_id: int, falhar: bool = False) -> dict[str, Any]:
    await asyncio.sleep(0.2)

    if falhar:
        raise TimeoutError("estoque-service indisponível")

    return {
        "produto_id": produto_id,
        "quantidade_em_estoque": 12,
        "disponivel": True,
    }


async def financeiro_service(produto_id: int, falhar: bool = False) -> dict[str, Any]:
    await asyncio.sleep(0.4)

    if falhar:
        raise TimeoutError("financeiro-service indisponível")

    return {
        "produto_id": produto_id,
        "preco": "49.90",
        "situacao": "regular",
    }


async def cliente_service(produto_id: int, falhar: bool = False) -> dict[str, Any]:
    await asyncio.sleep(0.3)

    if falhar:
        raise TimeoutError("cliente-service indisponível")

    return {
        "produto_id": produto_id,
        "nome": "Cliente Exemplo",
        "segmento": "varejo",
    }
