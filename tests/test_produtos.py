import pytest
from httpx import AsyncClient


@pytest.fixture
async def headers(client: AsyncClient) -> dict[str, str]:
    response = await client.post("/auth/token", json={"email": "admin@erp.com", "senha": "admin123"})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def test_sem_token(client: AsyncClient) -> None:
    response = await client.get("/produtos")

    assert response.status_code == 401


async def test_lista_com_paginacao(client: AsyncClient, headers: dict[str, str]) -> None:
    response = await client.get("/produtos", headers=headers)

    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert len(response.json()["itens"]) == 3

    response = await client.get("/produtos", headers=headers, params={"pagina": 2, "tamanho": 2})

    assert response.json()["total"] == 3
    assert len(response.json()["itens"]) == 1


async def test_filtro_nome_parcial(client: AsyncClient, headers: dict[str, str]) -> None:
    response = await client.get("/produtos", headers=headers, params={"nome": "Caderno"})

    assert response.json()["total"] == 1
    assert response.json()["itens"][0]["nome"] == "Caderno 200 folhas"


async def test_filtros_preco_e_estoque(client: AsyncClient, headers: dict[str, str]) -> None:
    response = await client.get("/produtos", headers=headers, params={"preco_min": 40, "preco_max": 60})

    assert response.json()["total"] == 1
    assert response.json()["itens"][0]["nome"] == "Mouse USB"

    response = await client.get("/produtos", headers=headers, params={"estoque_max": 10})

    assert response.json()["total"] == 2


async def test_faixa_invalida(client: AsyncClient, headers: dict[str, str]) -> None:
    response = await client.get("/produtos", headers=headers, params={"preco_min": 100, "preco_max": 10})

    assert response.status_code == 422
