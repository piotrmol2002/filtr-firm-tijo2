from collections.abc import AsyncIterator, Iterator, Sequence

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from testcontainers.community.postgres import PostgresContainer

from filtr_firm.api.app import app, get_today
from filtr_firm.db.models import CompanyRow
from filtr_firm.db.session import create_schema, make_engine, make_sessionmaker
from tests.builders import REFERENCE_DATE
from tests.integration.rows import Store

POSTGRES_IMAGE = "postgres:18-alpine"
# The same initdb flags as docker-compose.yml, so lower('MAŁOPOLSKIE') behaves as in production.
INITDB_ARGS = "--locale-provider=builtin --builtin-locale=C.UTF-8"


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    container = PostgresContainer(POSTGRES_IMAGE, driver="asyncpg").with_env(
        "POSTGRES_INITDB_ARGS", INITDB_ARGS
    )
    with container:
        yield container.get_connection_url()


@pytest.fixture(scope="session")
async def engine(database_url: str) -> AsyncIterator[AsyncEngine]:
    engine = make_engine(database_url)
    await create_schema(engine)
    yield engine
    await engine.dispose()


@pytest.fixture
async def sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    async with engine.begin() as connection:
        await connection.execute(text("TRUNCATE companies RESTART IDENTITY"))
    return make_sessionmaker(engine)


@pytest.fixture
def store(sessionmaker: async_sessionmaker[AsyncSession]) -> Store:
    async def add(rows: Sequence[CompanyRow]) -> None:
        async with sessionmaker() as session, session.begin():
            session.add_all(rows)

    return add


@pytest.fixture
async def client(sessionmaker: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncClient]:
    app.state.sessionmaker = sessionmaker
    app.dependency_overrides[get_today] = lambda: REFERENCE_DATE
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        yield http
    app.dependency_overrides.clear()
