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


async def test_criar_e_buscar_produto(
    client: AsyncClient,
    headers: dict[str, str],
    fake_arq,
) -> None:
    response = await client.post(
        "/produtos",
        headers=headers,
        json={"nome": "Monitor 24 polegadas", "preco": "699.00", "quantidade_em_estoque": 3},
    )

    assert response.status_code == 201
    produto = response.json()
    assert produto["nome"] == "Monitor 24 polegadas"
    assert float(produto["preco"]) == 699.0
    assert produto["quantidade_em_estoque"] == 3
    assert fake_arq.jobs == [("verificar_estoque_baixo", (produto["id"],), {})]

    response = await client.get(f"/produtos/{produto['id']}", headers=headers)

    assert response.status_code == 200
    assert response.json()["id"] == produto["id"]


async def test_atualizar_produto(
    client: AsyncClient,
    headers: dict[str, str],
    fake_arq,
) -> None:
    response = await client.post(
        "/produtos",
        headers=headers,
        json={"nome": "Produto Teste", "preco": "10.00", "quantidade_em_estoque": 1},
    )
    produto_id = response.json()["id"]
    fake_arq.jobs.clear()

    response = await client.patch(
        f"/produtos/{produto_id}",
        headers=headers,
        json={"quantidade_em_estoque": 42},
    )

    assert response.status_code == 200
    assert response.json()["quantidade_em_estoque"] == 42
    assert response.json()["nome"] == "Produto Teste"
    assert fake_arq.jobs == [("verificar_estoque_baixo", (produto_id,), {})]


async def test_deletar_produto(client: AsyncClient, headers: dict[str, str]) -> None:
    response = await client.post(
        "/produtos",
        headers=headers,
        json={"nome": "Produto Teste", "preco": "10.00", "quantidade_em_estoque": 1},
    )
    produto_id = response.json()["id"]

    response = await client.delete(f"/produtos/{produto_id}", headers=headers)

    assert response.status_code == 204

    response = await client.get(f"/produtos/{produto_id}", headers=headers)

    assert response.status_code == 404

    response = await client.delete(f"/produtos/{produto_id}", headers=headers)

    assert response.status_code == 404


async def test_validacoes_produto(client: AsyncClient, headers: dict[str, str]) -> None:
    invalidos = [
        {"nome": "Produto", "preco": "-1", "quantidade_em_estoque": 1},
        {"nome": "123", "preco": "10", "quantidade_em_estoque": 1},
        {"nome": "Produto", "preco": "10", "quantidade_em_estoque": -1},
    ]

    for payload in invalidos:
        response = await client.post("/produtos", headers=headers, json=payload)

        assert response.status_code == 422
