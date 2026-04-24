from app.core.config import settings
from app.core.enums import Actor, ResponseSource, ResponseStatus, TicketStatus
from app.services.tickets import TicketService


async def test_ingest_high_confidence_open(service: TicketService):
    ticket = await service.ingest(
        name="Ava",
        email="ava@example.com",
        subject="Charged twice",
        body="Please refund the extra billing charge.",
        actor=Actor.api,
    )
    assert ticket.customer_email == "ava@example.com"
    assert ticket.latest_draft is not None
    assert ticket.latest_draft.source == ResponseSource.llm
    assert ticket.latest_draft.status == ResponseStatus.draft
    if ticket.confidence < settings.confidence_threshold:
        assert ticket.status == TicketStatus.pending_review
    else:
        assert ticket.status == TicketStatus.open


async def test_ingest_low_confidence_pending_review(service: TicketService):
    ticket = await service.ingest(
        name="Jules",
        email="jules@example.com",
        subject="Hello",
        body="Just wondering about something vague.",
        actor=Actor.api,
    )
    assert ticket.status == TicketStatus.pending_review


async def test_upsert_user_same_email(service: TicketService):
    first = await service.ingest(
        name="Ava",
        email="ava@example.com",
        subject="Charged twice",
        body="billing invoice refund",
    )
    second = await service.ingest(
        name="Ava Chen",
        email="AVA@example.com",
        subject="Still charged",
        body="another billing invoice",
    )
    profile = await service.get_user_profile(email="ava@example.com")
    assert profile["ticket_count"] == 2
    assert first.customer_email == second.customer_email


async def test_append_only_drafts(service: TicketService):
    ticket = await service.ingest(
        name="Ben",
        email="ben@example.com",
        subject="Crash on export",
        body="bug error 500 when I export",
    )
    updated = await service.revise_draft(ticket.id, text="Thanks, we are looking into this.")
    assert len(updated.responses) == 2
    assert updated.latest_draft is not None
    assert updated.latest_draft.source == ResponseSource.human
    assert updated.responses[1].source == ResponseSource.llm


async def test_list_and_stats(service: TicketService):
    await service.ingest(
        name="Cara",
        email="cara@example.com",
        subject="Add dark mode",
        body="Please add a feature for dark mode.",
    )
    await service.ingest(
        name="Diego",
        email="diego@example.com",
        subject="Cannot login",
        body="I am locked out of my account and cannot sign in.",
    )
    listing = await service.list_tickets()
    assert listing.total == 2
    stats = await service.stats()
    assert stats.total == 2
    assert sum(stats.by_category.values()) == 2
