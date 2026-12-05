from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Produto


@dataclass
class PaginaProdutos:
    itens: Sequence[Produto]
    total: int


class ProdutosRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_by_id(self, produto_id: int) -> Produto | None:
        return await self.session.get(Produto, produto_id)

    async def create(self, produto: Produto) -> Produto:
        self.session.add(produto)
        await self.session.commit()
        await self.session.refresh(produto)

        return produto

    async def update(self, produto: Produto) -> Produto:
        await self.session.commit()
        await self.session.refresh(produto)

        return produto

    async def delete(self, produto: Produto) -> None:
        await self.session.delete(produto)
        await self.session.commit()

    async def listar(
        self,
        pagina: int | None = None,
        tamanho: int | None = None,
        nome: str | None = None,
        preco_min: Decimal | None = None,
        preco_max: Decimal | None = None,
        estoque_min: int | None = None,
        estoque_max: int | None = None,
    ) -> PaginaProdutos:
        stmt = select(Produto)

        if nome is not None:
            stmt = stmt.where(Produto.nome.ilike(f"%{nome}%"))

        if preco_min is not None:
            stmt = stmt.where(Produto.preco >= preco_min)

        if preco_max is not None:
            stmt = stmt.where(Produto.preco <= preco_max)

        if estoque_min is not None:
            stmt = stmt.where(Produto.quantidade_em_estoque >= estoque_min)

        if estoque_max is not None:
            stmt = stmt.where(Produto.quantidade_em_estoque <= estoque_max)

        total = await self.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0

        offset = 0
        if pagina is not None and tamanho is not None:
            offset = (pagina - 1) * tamanho

        itens = (
            await self.session.scalars(stmt.order_by(Produto.id).offset(offset).limit(tamanho))
        ).all()

        return PaginaProdutos(itens=itens, total=total)
