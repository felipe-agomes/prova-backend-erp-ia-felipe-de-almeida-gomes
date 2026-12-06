from httpx import AsyncClient


async def test_visao_completa(client: AsyncClient) -> None:
    response = await client.get("/agregacao/produtos/1/visao")

    assert response.status_code == 200
    body = response.json()
    assert body["completo"] is True
    assert set(body["fontes"]) == {"estoque", "financeiro", "cliente"}
    assert all(fonte["ok"] for fonte in body["fontes"].values())


async def test_visao_com_falha_parcial(client: AsyncClient) -> None:
    response = await client.get(
        "/agregacao/produtos/1/visao",
        params={"simular_falha": "financeiro"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["completo"] is False
    assert body["fontes"]["financeiro"]["ok"] is False
    assert body["fontes"]["estoque"]["ok"] is True
    assert body["fontes"]["cliente"]["ok"] is True


async def test_visao_com_todas_as_falhas(client: AsyncClient) -> None:
    response = await client.get(
        "/agregacao/produtos/1/visao",
        params={"simular_falha": "estoque,financeiro,cliente"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["completo"] is False
    assert all(not fonte["ok"] for fonte in body["fontes"].values())
