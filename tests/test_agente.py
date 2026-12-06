import pytest
from httpx import AsyncClient

from app.agente.parser import interpretar
from app.core.config import get_settings


@pytest.fixture
async def headers(client: AsyncClient) -> dict[str, str]:
    response = await client.post("/auth/token", json={"email": "admin@erp.com", "senha": "admin123"})

    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.mark.parametrize(
    ("pergunta", "operador", "valor"),
    [
        ("Quais produtos estão com estoque abaixo de 10 unidades?", "<", 10),
        ("estoque menor que 5", "<", 5),
        ("ESTOQUE ACIMA DE 20", ">", 20),
        ("estoque no máximo 10", "<=", 10),
        ("estoque no mínimo 3", ">=", 3),
        ("estoque igual a 7", "=", 7),
    ],
)
def test_interpretar(pergunta: str, operador: str, valor: int) -> None:
    intencao = interpretar(pergunta)

    assert intencao is not None
    assert intencao.campo == "quantidade_em_estoque"
    assert intencao.operador == operador
    assert intencao.valor == valor


def test_interpretar_estoque_baixo() -> None:
    intencao = interpretar("quais produtos estão com estoque baixo?")

    assert intencao is not None
    assert intencao.operador == "<="
    assert intencao.valor == get_settings().low_stock_threshold


def test_interpretar_pergunta_nao_suportada() -> None:
    assert interpretar("qual é o produto mais caro?") is None


async def test_perguntar(client: AsyncClient, headers: dict[str, str]) -> None:
    response = await client.post(
        "/agente/perguntar",
        headers=headers,
        json={"pergunta": "Quais produtos estão com estoque abaixo de 10 unidades?"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["interpretacao"] == {
        "campo": "quantidade_em_estoque",
        "operador": "<",
        "valor": 10,
    }
    assert body["total"] == 2
    assert {produto["nome"] for produto in body["produtos"]} == {"Caderno 200 folhas", "Mouse USB"}


async def test_perguntar_sem_token(client: AsyncClient) -> None:
    response = await client.post(
        "/agente/perguntar",
        json={"pergunta": "estoque abaixo de 10"},
    )

    assert response.status_code == 401


async def test_perguntar_nao_entendida(client: AsyncClient, headers: dict[str, str]) -> None:
    response = await client.post(
        "/agente/perguntar",
        headers=headers,
        json={"pergunta": "qual é o produto mais caro?"},
    )

    assert response.status_code == 422
