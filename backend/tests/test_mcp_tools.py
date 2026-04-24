"""MCP tools wrap TicketService; test the service contract they call."""

from app.core.enums import Actor, TicketStatus
from app.services.tickets import TicketService


async def test_mcp_equivalent_ingest_and_stats(service: TicketService):
    ticket = await service.ingest(
        name="Elena",
        email="elena@example.com",
        subject="How do I connect Slack",
        body="Setup times out when I try to install the integration.",
        actor=Actor.mcp,
    )
    stats = await service.stats()
    assert stats.total == 1
    updated = await service.update_status(ticket.id, TicketStatus.resolved, actor=Actor.mcp)
    assert updated.status == TicketStatus.resolved
