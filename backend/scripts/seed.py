"""Seed 10 sample tickets using the mock NLP path."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
os.environ.setdefault("NLP_MODE", "mock")

from app.core.config import get_settings  # noqa: E402
from app.core.enums import Actor  # noqa: E402
from app.db.pg import get_pool  # noqa: E402
from app.services.nlp import NlpService  # noqa: E402
from app.services.tickets import TicketService  # noqa: E402

SAMPLES = [
    ("Ava Chen", "ava@example.com", "Charged twice this month",
     "I was billed twice for the Pro plan. Please refund the extra charge immediately."),
    ("Ben Ortiz", "ben@example.com", "App crashes on export",
     "Every time I click Export PDF the app throws a 500 and the page goes blank."),
    ("Cara Singh", "cara@example.com", "Please add dark mode",
     "It would be nice to have a dark theme for the dashboard. Feature request."),
    ("Diego Alvarez", "diego@example.com", "Locked out of my account",
     "I reset my password twice and still cannot sign in. 2FA keeps failing."),
    ("Elena Park", "elena@example.com", "How do I connect Slack?",
     "Setup docs are unclear. Timeouts when I try to install the Slack integration."),
    ("Farid Khan", "farid@example.com", "Invoice missing VAT number",
     "Our billing invoice does not show the VAT ID we submitted last quarter."),
    ("Gina Rossi", "gina@example.com", "Search results are empty",
     "Search used to work. Now every query returns nothing. Looks like a bug."),
    ("Hiro Tanaka", "hiro@example.com", "Wishlist: CSV export",
     "Please add a feature to export tickets as CSV for our weekly report."),
    ("Imani Cole", "imani@example.com", "Cannot enable 2FA",
     "Account settings will not save my authenticator app. I am locked out of admin."),
    ("Jules Meyer", "jules@example.com", "General question about pricing",
     "Just wondering how seats work if we add two contractors next month."),
]


async def main() -> None:
    get_settings.cache_clear()
    pool = await get_pool()
    async with pool.connection() as conn:
        service = TicketService(conn, nlp=NlpService(force_mock=True))
        for name, email, subject, body in SAMPLES:
            detail = await service.ingest(
                name=name, email=email, subject=subject, body=body, actor=Actor.system
            )
            print(f"{detail.id}  {detail.category:20}  {detail.status:16}  {detail.subject}")


if __name__ == "__main__":
    asyncio.run(main())
