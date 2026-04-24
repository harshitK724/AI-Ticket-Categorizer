from typing import Annotated

from fastapi import Depends, Header
from psycopg import AsyncConnection

from app.core.enums import Actor
from app.db.pg import get_connection
from app.services.tickets import TicketService


def parse_actor(x_actor: Annotated[str | None, Header()] = None) -> Actor:
    if not x_actor:
        return Actor.api
    try:
        return Actor(x_actor)
    except ValueError:
        return Actor.api


async def get_ticket_service(
    conn: Annotated[AsyncConnection, Depends(get_connection)],
) -> TicketService:
    return TicketService(conn)
