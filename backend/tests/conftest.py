from collections.abc import AsyncGenerator
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from psycopg import AsyncConnection, sql
from psycopg.rows import dict_row

from app.core.config import get_settings, settings
from app.db.migrate import apply_schema
from app.db.pg import get_connection, postgres_dsn
from app.main import create_app
from app.services.nlp import NlpService
from app.services.tickets import TicketService


@pytest.fixture
def nlp() -> NlpService:
    return NlpService(force_mock=True)


@pytest.fixture
async def conn() -> AsyncGenerator[AsyncConnection, None]:
    try:
        connection = await AsyncConnection.connect(
            postgres_dsn(settings.database_url), row_factory=dict_row
        )
    except Exception as exc:
        pytest.skip(f"PostgreSQL is not available: {exc}")
    schema = f"test_{uuid.uuid4().hex[:12]}"
    ident = sql.Identifier(schema)
    await connection.execute(sql.SQL("CREATE SCHEMA {}").format(ident))
    await connection.execute(sql.SQL("SET search_path TO {}, public").format(ident))
    await apply_schema(connection)
    await connection.commit()
    try:
        yield connection
    finally:
        await connection.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(ident))
        await connection.commit()
        await connection.close()


@pytest.fixture
def service(conn: AsyncConnection, nlp: NlpService) -> TicketService:
    return TicketService(conn, nlp=nlp)


@pytest.fixture
async def client(conn: AsyncConnection, nlp: NlpService) -> AsyncGenerator[AsyncClient, None]:
    get_settings.cache_clear()
    app = create_app()

    async def override_connection():
        yield conn

    app.dependency_overrides[get_connection] = override_connection
    original = TicketService.__init__

    def patched(self, db, nlp_svc=None):
        original(self, db, nlp_svc or nlp)

    TicketService.__init__ = patched  # type: ignore[method-assign]
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    TicketService.__init__ = original  # type: ignore[method-assign]
    app.dependency_overrides.clear()
