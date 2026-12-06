import asyncio

import pytest

from app.integrations import resiliencia
from app.integrations.resiliencia import com_resiliencia


async def test_sucesso() -> None:
    async def chamada() -> dict[str, int]:
        return {"valor": 1}

    resultado = await com_resiliencia(chamada)

    assert resultado == {"ok": True, "dados": {"valor": 1}}


async def test_retry_em_timeout() -> None:
    chamadas = 0

    async def chamada() -> dict[str, int]:
        nonlocal chamadas
        chamadas += 1

        if chamadas == 1:
            raise TimeoutError("timeout")

        return {"valor": 1}

    resultado = await com_resiliencia(chamada)

    assert resultado == {"ok": True, "dados": {"valor": 1}}
    assert chamadas == 2


async def test_erro_permanente_nao_repete() -> None:
    chamadas = 0

    async def chamada() -> dict[str, int]:
        nonlocal chamadas
        chamadas += 1
        raise ValueError("erro permanente")

    resultado = await com_resiliencia(chamada)

    assert resultado == {"ok": False, "erro": "erro permanente"}
    assert chamadas == 1


async def test_timeout_real(monkeypatch: pytest.MonkeyPatch) -> None:
    async def chamada() -> dict[str, int]:
        await asyncio.sleep(0.05)
        return {"valor": 1}

    monkeypatch.setattr(resiliencia, "TIMEOUT", 0.01)

    resultado = await com_resiliencia(chamada)

    assert resultado["ok"] is False
    assert "timeout" in resultado["erro"]
