import logging

from app.core.config import get_settings
from app.db.models import Produto
from app.db.session import SessionFactory

settings = get_settings()
logger = logging.getLogger(__name__)


async def verificar_estoque_baixo(ctx, produto_id: int) -> None:
    async with SessionFactory() as session:
        produto = await session.get(Produto, produto_id)

        if produto is None:
            return

        if produto.quantidade_em_estoque <= settings.low_stock_threshold:
            logger.warning(
                "Estoque baixo: %s (%s unidades)",
                produto.nome,
                produto.quantidade_em_estoque,
            )
