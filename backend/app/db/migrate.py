from __future__ import annotations

import asyncio
from pathlib import Path

from psycopg import AsyncConnection
from psycopg.rows import dict_row

from app.db.pg import postgres_dsn

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def _statements(sql: str) -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    for line in sql.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        buf.append(line)
        if stripped.endswith(";"):
            parts.append("\n".join(buf).rstrip().rstrip(";"))
            buf = []
    if buf:
        leftover = "\n".join(buf).strip()
        if leftover:
            parts.append(leftover.rstrip(";"))
    return parts


async def apply_schema(conn: AsyncConnection) -> None:
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    for statement in _statements(sql):
        await conn.execute(statement)


async def main() -> None:
    async with await AsyncConnection.connect(postgres_dsn(), row_factory=dict_row) as conn:
        await apply_schema(conn)
        await conn.commit()
    print("schema applied")


if __name__ == "__main__":
    asyncio.run(main())
