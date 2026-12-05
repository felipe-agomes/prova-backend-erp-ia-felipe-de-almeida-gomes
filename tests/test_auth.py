from httpx import AsyncClient


async def test_login(client: AsyncClient) -> None:
    response = await client.post("/auth/token", json={"email": "admin@erp.com", "senha": "admin123"})

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


async def test_login_senha_errada(client: AsyncClient) -> None:
    response = await client.post("/auth/token", json={"email": "admin@erp.com", "senha": "errada"})

    assert response.status_code == 401


async def test_login_email_inexistente(client: AsyncClient) -> None:
    response = await client.post("/auth/token", json={"email": "naoexiste@erp.com", "senha": "admin123"})

    assert response.status_code == 401
