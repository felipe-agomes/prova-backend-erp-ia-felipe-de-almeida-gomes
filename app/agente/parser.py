import re
import unicodedata
from dataclasses import dataclass

from app.core.config import get_settings

CAMPOS_ESTOQUE = "quantidade_em_estoque"

PADROES = (
    (r"estoque\s+(?:abaixo(?: de)?|menor que|inferior a|<)\s*(\d+)", "<"),
    (r"estoque\s+(?:acima(?: de)?|maior que|superior a|>)\s*(\d+)", ">"),
    (r"estoque\s+(?:no maximo|ate)\s*(\d+)", "<="),
    (r"estoque\s+(?:no minimo|a partir de)\s*(\d+)", ">="),
    (r"estoque\s+(?:igual a|exatamente|=)\s*(\d+)", "="),
)


@dataclass
class Intencao:
    campo: str
    operador: str
    valor: int


def normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()

    return " ".join(sem_acento.lower().split())


def interpretar(pergunta: str) -> Intencao | None:
    texto = normalizar(pergunta)

    if "estoque baixo" in texto:
        return Intencao(CAMPOS_ESTOQUE, "<=", get_settings().low_stock_threshold)

    for padrao, operador in PADROES:
        match = re.search(padrao, texto)

        if match:
            return Intencao(CAMPOS_ESTOQUE, operador, int(match.group(1)))

    return None
