from collections.abc import AsyncIterator
from decimal import Decimal

import fakeredis.aioredis
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.security import password_hash
from app.db.base import Base
from app.db.models import Produto, Usuario
from app.db.session import get_session
from app.main import app


class FakeArq:
    def __init__(self) -> None:
        self.jobs: list[tuple[str, tuple, dict]] = []

    async def enqueue_job(self, name: str, *args, **kwargs) -> None:
        self.jobs.append((name, args, kwargs))


@pytest.fixture(autouse=True)
async def fake_redis():
    fake = fakeredis.aioredis.FakeRedis(decode_responses=True)
    app.state.redis = fake

    yield fake

    await fake.aclose()


@pytest.fixture(autouse=True)
async def fake_arq():
    fake = FakeArq()
    app.state.arq = fake

    yield fake


@pytest.fixture
async def engine():
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()


@pytest.fixture
async def session_factory(engine):
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async with factory() as session:
        session.add(
            Usuario(
                nome="Administrador",
                email="admin@erp.com",
                senha_hash=password_hash.hash("admin123"),
            )
        )
        session.add_all(
            [
                Produto(nome="Caderno 200 folhas", preco=Decimal("19.90"), quantidade_em_estoque=8),
                Produto(nome="Mouse USB", preco=Decimal("49.90"), quantidade_em_estoque=0),
                Produto(nome="Teclado ABNT2", preco=Decimal("89.90"), quantidade_em_estoque=25),
            ]
        )
        await session.commit()

    return factory


@pytest.fixture
async def client(session_factory) -> AsyncIterator[AsyncClient]:
    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http_client:
        yield http_client

    app.dependency_overrides.clear()
