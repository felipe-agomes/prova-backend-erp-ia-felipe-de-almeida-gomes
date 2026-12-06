import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

TIMEOUT = 1.5
TENTATIVAS = 2
BACKOFF = 0.2


async def com_resiliencia(
    chamada: Callable[[], Awaitable[dict[str, Any]]],
) -> dict[str, Any]:
    for tentativa in range(1, TENTATIVAS + 1):
        try:
            async with asyncio.timeout(TIMEOUT):
                dados = await chamada()

            return {"ok": True, "dados": dados}

        except (TimeoutError, ConnectionError) as exc:
            if tentativa == TENTATIVAS:
                return {"ok": False, "erro": str(exc) or "timeout"}

            await asyncio.sleep(BACKOFF * tentativa)

        except Exception as exc:
            return {"ok": False, "erro": str(exc)}

    return {"ok": False, "erro": "falha inesperada"}
