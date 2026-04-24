from __future__ import annotations

import json
import uuid
from collections.abc import Awaitable, Callable
from typing import TypeVar

from mcp.server.mcpserver import MCPServer

from app.core.enums import Actor, Category, TicketStatus
from app.db.pg import get_pool
from app.services.tickets import TicketNotFoundError, TicketService, UserNotFoundError

T = TypeVar("T")

mcp = MCPServer(
    name="ticket-categorizer",
    instructions=(
        "Support ticket tools backed by PostgreSQL. "
        "Do not invent ticket IDs. Do not run SQL. "
        "Do not approve a draft unless the user explicitly asked to approve."
    ),
)


async def _with_service(fn: Callable[[TicketService], Awaitable[T]]) -> T:
    pool = await get_pool()
    async with pool.connection() as conn:
        return await fn(TicketService(conn))


def _err(exc: Exception) -> str:
    return json.dumps({"error": str(exc)})


@mcp.tool()
async def ingest_ticket(
    customer_name: str,
    customer_email: str,
    subject: str,
    body: str,
) -> str:
    """Create a ticket, classify it with NLP, and persist a draft reply. Never invent customer data."""

    async def _run(service: TicketService) -> str:
        detail = await service.ingest(
            name=customer_name,
            email=customer_email,
            subject=subject,
            body=body,
            actor=Actor.mcp,
        )
        return detail.model_dump_json()

    try:
        return await _with_service(_run)
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def get_ticket(ticket_id: str) -> str:
    """Fetch one ticket and its latest draft by UUID."""

    async def _run(service: TicketService) -> str:
        return (await service.get_ticket(uuid.UUID(ticket_id))).model_dump_json()

    try:
        return await _with_service(_run)
    except (TicketNotFoundError, ValueError) as exc:
        return _err(exc)


@mcp.tool()
async def list_tickets(
    category: str | None = None,
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> str:
    """List tickets. Optional category and status filters. Do not invent IDs from this list."""

    async def _run(service: TicketService) -> str:
        result = await service.list_tickets(
            category=Category(category) if category else None,
            status=TicketStatus(status) if status else None,
            limit=limit,
            offset=offset,
        )
        return result.model_dump_json()

    try:
        return await _with_service(_run)
    except ValueError as exc:
        return _err(exc)


@mcp.tool()
async def search_tickets(query: str, limit: int = 20) -> str:
    """Search ticket subject and body. Use this instead of guessing SQL."""

    async def _run(service: TicketService) -> str:
        result = await service.list_tickets(q=query, limit=limit)
        return result.model_dump_json()

    return await _with_service(_run)


@mcp.tool()
async def update_ticket_status(ticket_id: str, status: str) -> str:
    """Set ticket status to open, pending_review, or resolved."""

    async def _run(service: TicketService) -> str:
        return (
            await service.update_status(
                uuid.UUID(ticket_id), TicketStatus(status), actor=Actor.mcp
            )
        ).model_dump_json()

    try:
        return await _with_service(_run)
    except (TicketNotFoundError, ValueError) as exc:
        return _err(exc)


@mcp.tool()
async def revise_draft(
    ticket_id: str,
    text: str | None = None,
    regenerate: bool = False,
) -> str:
    """Save a human-edited draft, or regenerate with NLP when regenerate=true. Does not approve."""

    async def _run(service: TicketService) -> str:
        return (
            await service.revise_draft(
                uuid.UUID(ticket_id),
                text=text,
                regenerate=regenerate,
                actor=Actor.mcp,
            )
        ).model_dump_json()

    try:
        return await _with_service(_run)
    except (TicketNotFoundError, ValueError) as exc:
        return _err(exc)


@mcp.tool()
async def get_user_profile(email: str | None = None, user_id: str | None = None) -> str:
    """Look up a customer profile and ticket count by email or user UUID."""

    async def _run(service: TicketService) -> str:
        data = await service.get_user_profile(
            email=email,
            user_id=uuid.UUID(user_id) if user_id else None,
        )
        return json.dumps(data, default=str)

    try:
        return await _with_service(_run)
    except (UserNotFoundError, ValueError) as exc:
        return _err(exc)


@mcp.tool()
async def ticket_history(email: str | None = None, user_id: str | None = None) -> str:
    """List prior tickets for a customer by email or user UUID."""

    async def _run(service: TicketService) -> str:
        data = await service.ticket_history(
            email=email,
            user_id=uuid.UUID(user_id) if user_id else None,
        )
        return json.dumps(data, default=str)

    try:
        return await _with_service(_run)
    except (UserNotFoundError, ValueError) as exc:
        return _err(exc)


@mcp.tool()
async def category_stats() -> str:
    """Return ticket counts by category and status from SQL aggregates."""

    async def _run(service: TicketService) -> str:
        return (await service.stats()).model_dump_json()

    return await _with_service(_run)


@mcp.resource("ticket://{ticket_id}")
async def ticket_resource(ticket_id: str) -> str:
    """JSON snapshot of one ticket."""

    async def _run(service: TicketService) -> str:
        return (await service.get_ticket(uuid.UUID(ticket_id))).model_dump_json()

    try:
        return await _with_service(_run)
    except (TicketNotFoundError, ValueError) as exc:
        return _err(exc)


@mcp.resource("schema://tickets")
def tickets_schema() -> str:
    """Column meanings for the tickets table. Agents must use tools, never raw SQL."""
    return (
        "tickets table (read via tools only):\n"
        "- id: UUID primary key\n"
        "- user_id: customer UUID\n"
        "- subject, body: original unstructured text\n"
        "- category: billing | bug_report | feature_request | account_access | "
        "technical_support | other\n"
        "- subcategory: optional short label\n"
        "- priority: low | medium | high | urgent\n"
        "- sentiment: frustrated | neutral | positive\n"
        "- confidence: 0-1 model certainty\n"
        "- status: open | pending_review | resolved\n"
        "- summary: short NLP summary\n"
        "ticket_responses: append-only drafts (llm|human), status draft|approved\n"
        "audit_logs: ingest, status_change, draft_save, draft_regenerate, draft_approve\n"
    )


@mcp.prompt()
def triage_ticket() -> str:
    """Ingest a ticket then summarize category and confidence."""
    return (
        "Ask the user for customer name, email, subject, and body. "
        "Call ingest_ticket. Then report category, confidence, status, and a one-line summary. "
        "If confidence is below 0.7, say the ticket is pending human review."
    )


@mcp.prompt()
def empathetic_reply() -> str:
    """Load a ticket and revise the draft for tone."""
    return (
        "Ask for a ticket_id. Call get_ticket. Review the latest draft. "
        "If the user wants a rewrite, call revise_draft with regenerate=true or with their text. "
        "Do not approve unless they explicitly ask."
    )


def run() -> None:
    mcp.run(transport="stdio")
