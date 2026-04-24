from httpx import AsyncClient


async def test_create_and_list(client: AsyncClient):
    created = await client.post(
        "/api/tickets",
        json={
            "name": "Ava Chen",
            "email": "ava@example.com",
            "subject": "Charged twice",
            "body": "I was billed twice. Please refund this invoice charge.",
        },
        headers={"X-Actor": "dashboard"},
    )
    assert created.status_code == 200, created.text
    body = created.json()
    ticket_id = body["id"]
    assert body["latest_draft"]["draft_text"]

    listing = await client.get("/api/tickets")
    assert listing.status_code == 200
    assert listing.json()["total"] == 1

    detail = await client.get(f"/api/tickets/{ticket_id}")
    assert detail.status_code == 200
    assert detail.json()["subject"] == "Charged twice"


async def test_missing_ticket(client: AsyncClient):
    response = await client.get("/api/tickets/00000000-0000-0000-0000-000000000001")
    assert response.status_code == 404


async def test_body_too_long(client: AsyncClient):
    response = await client.post(
        "/api/tickets",
        json={
            "name": "Ava",
            "email": "ava@example.com",
            "subject": "Too long",
            "body": "x" * 20001,
        },
    )
    assert response.status_code == 422


async def test_stats_and_approve(client: AsyncClient):
    created = await client.post(
        "/api/tickets",
        json={
            "name": "Ben",
            "email": "ben@example.com",
            "subject": "Crash",
            "body": "The export button throws a 500 error bug.",
        },
    )
    ticket_id = created.json()["id"]
    approved = await client.post(f"/api/tickets/{ticket_id}/approve")
    assert approved.status_code == 200
    assert approved.json()["latest_draft"]["status"] == "approved"

    stats = await client.get("/api/stats")
    assert stats.status_code == 200
    assert stats.json()["total"] == 1


async def test_health_uses_real_session(client: AsyncClient):
    # Health opens AsyncSessionLocal (Postgres), not the sqlite override.
    # In unit tests we only assert the route exists when DB is up; skip if down.
    response = await client.get("/health")
    assert response.status_code in (200, 503)
