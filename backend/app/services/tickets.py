from __future__ import annotations

import logging
import re
import uuid
from typing import Any

from psycopg import AsyncConnection
from psycopg.types.json import Jsonb

from app.core.config import settings
from app.core.enums import Actor, Category, ResponseSource, ResponseStatus, TicketStatus
from app.schemas.nlp import SimilarTicket
from app.schemas.stats import StatsResponse
from app.schemas.ticket import (
    ResponseOut,
    TicketDetail,
    TicketListResponse,
    TicketSummary,
    UserOut,
)
from app.services.nlp import NlpService

logger = logging.getLogger(__name__)

_WILDCARD = re.compile(r"([%_\\])")


def _escape_like(value: str) -> str:
    return _WILDCARD.sub(r"\\\1", value)


class TicketNotFoundError(Exception):
    def __init__(self, ticket_id: uuid.UUID) -> None:
        super().__init__(f"ticket {ticket_id} not found")
        self.ticket_id = ticket_id


class UserNotFoundError(Exception):
    def __init__(self, ident: str) -> None:
        super().__init__(f"user {ident} not found")
        self.ident = ident


class TicketService:
    def __init__(self, conn: AsyncConnection, nlp: NlpService | None = None) -> None:
        self.conn = conn
        self.nlp = nlp or NlpService()

    async def ingest(
        self,
        *,
        name: str,
        email: str,
        subject: str,
        body: str,
        actor: Actor = Actor.api,
    ) -> TicketDetail:
        user = await self._upsert_user(email=email.strip().lower(), name=name.strip())
        similar = await self._recent_summaries(limit=5)
        nlp = await self.nlp.classify_and_draft(subject.strip(), body.strip(), similar)
        status = (
            TicketStatus.pending_review
            if nlp.confidence < settings.confidence_threshold
            else TicketStatus.open
        )
        ticket_id = uuid.uuid4()
        await self.conn.execute(
            """
            INSERT INTO tickets (
                id, user_id, subject, body, category, subcategory, priority,
                sentiment, confidence, status, summary, raw_llm_payload
            ) VALUES (
                %(id)s, %(user_id)s, %(subject)s, %(body)s, %(category)s, %(subcategory)s,
                %(priority)s, %(sentiment)s, %(confidence)s, %(status)s, %(summary)s, %(payload)s
            )
            """,
            {
                "id": ticket_id,
                "user_id": user["id"],
                "subject": subject.strip(),
                "body": body.strip(),
                "category": nlp.category.value,
                "subcategory": nlp.subcategory,
                "priority": nlp.priority.value,
                "sentiment": nlp.sentiment.value,
                "confidence": nlp.confidence,
                "status": status.value,
                "summary": nlp.summary,
                "payload": Jsonb(nlp.model_dump()),
            },
        )
        await self.conn.execute(
            """
            INSERT INTO ticket_responses (id, ticket_id, draft_text, source, status, model_name)
            VALUES (%(id)s, %(ticket_id)s, %(draft_text)s, %(source)s, %(status)s, %(model_name)s)
            """,
            {
                "id": uuid.uuid4(),
                "ticket_id": ticket_id,
                "draft_text": nlp.draft_response,
                "source": ResponseSource.llm.value,
                "status": ResponseStatus.draft.value,
                "model_name": "mock" if self.nlp.force_mock else settings.openai_model,
            },
        )
        await self._audit(
            ticket_id,
            "ingest",
            actor,
            {
                "category": nlp.category.value,
                "confidence": nlp.confidence,
                "status": status.value,
                "rationale": nlp.rationale,
            },
        )
        await self.conn.commit()
        logger.info("ticket_ingested", extra={"ticket_id": ticket_id})
        return await self.get_ticket(ticket_id)

    async def get_ticket(self, ticket_id: uuid.UUID) -> TicketDetail:
        row = await self._load_ticket(ticket_id)
        if row is None:
            raise TicketNotFoundError(ticket_id)
        responses = await self._load_responses(ticket_id)
        return self._to_detail(row, responses)

    async def list_tickets(
        self,
        *,
        category: Category | None = None,
        status: TicketStatus | None = None,
        q: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> TicketListResponse:
        limit = min(max(limit, 1), 200)
        offset = max(offset, 0)
        where, params = self._where(category, status, q)
        count = await self.conn.execute(
            f"SELECT COUNT(*) AS n FROM tickets t JOIN users u ON u.id = t.user_id {where}",
            params,
        )
        total = int((await count.fetchone())["n"])
        params = {**params, "limit": limit, "offset": offset}
        result = await self.conn.execute(
            f"""
            SELECT t.*, u.name AS customer_name, u.email AS customer_email
            FROM tickets t
            JOIN users u ON u.id = t.user_id
            {where}
            ORDER BY t.created_at DESC
            LIMIT %(limit)s OFFSET %(offset)s
            """,
            params,
        )
        rows = await result.fetchall()
        return TicketListResponse(
            items=[self._to_summary(row) for row in rows],
            total=total,
            limit=limit,
            offset=offset,
        )

    async def update_status(
        self,
        ticket_id: uuid.UUID,
        status: TicketStatus,
        actor: Actor = Actor.api,
    ) -> TicketDetail:
        row = await self._load_ticket(ticket_id)
        if row is None:
            raise TicketNotFoundError(ticket_id)
        await self.conn.execute(
            "UPDATE tickets SET status = %(status)s, updated_at = NOW() WHERE id = %(id)s",
            {"status": status.value, "id": ticket_id},
        )
        await self._audit(
            ticket_id,
            "status_change",
            actor,
            {"from": row["status"], "to": status.value},
        )
        await self.conn.commit()
        logger.info("ticket_status_changed", extra={"ticket_id": ticket_id})
        return await self.get_ticket(ticket_id)

    async def revise_draft(
        self,
        ticket_id: uuid.UUID,
        *,
        text: str | None = None,
        regenerate: bool = False,
        actor: Actor = Actor.api,
    ) -> TicketDetail:
        row = await self._load_ticket(ticket_id)
        if row is None:
            raise TicketNotFoundError(ticket_id)
        if regenerate:
            similar = [
                SimilarTicket(category=Category(row["category"]), summary=row["summary"]),
                *await self._recent_summaries(limit=4, exclude_id=ticket_id),
            ]
            nlp = await self.nlp.classify_and_draft(row["subject"], row["body"], similar)
            new_status = (
                TicketStatus.pending_review.value
                if nlp.confidence < settings.confidence_threshold
                else row["status"]
            )
            await self.conn.execute(
                """
                UPDATE tickets SET
                    category = %(category)s,
                    subcategory = %(subcategory)s,
                    priority = %(priority)s,
                    sentiment = %(sentiment)s,
                    confidence = %(confidence)s,
                    summary = %(summary)s,
                    raw_llm_payload = %(payload)s,
                    status = %(status)s,
                    updated_at = NOW()
                WHERE id = %(id)s
                """,
                {
                    "category": nlp.category.value,
                    "subcategory": nlp.subcategory,
                    "priority": nlp.priority.value,
                    "sentiment": nlp.sentiment.value,
                    "confidence": nlp.confidence,
                    "summary": nlp.summary,
                    "payload": Jsonb(nlp.model_dump()),
                    "status": new_status,
                    "id": ticket_id,
                },
            )
            draft_text = nlp.draft_response
            source = ResponseSource.llm
            model_name = "mock" if self.nlp.force_mock else settings.openai_model
            action = "draft_regenerate"
        else:
            if not text or not text.strip():
                raise ValueError("text is required when regenerate is false")
            draft_text = text.strip()
            source = ResponseSource.human
            model_name = None
            action = "draft_save"
            await self.conn.execute(
                "UPDATE tickets SET updated_at = NOW() WHERE id = %(id)s",
                {"id": ticket_id},
            )
        await self.conn.execute(
            """
            INSERT INTO ticket_responses (id, ticket_id, draft_text, source, status, model_name)
            VALUES (%(id)s, %(ticket_id)s, %(draft_text)s, %(source)s, %(status)s, %(model_name)s)
            """,
            {
                "id": uuid.uuid4(),
                "ticket_id": ticket_id,
                "draft_text": draft_text,
                "source": source.value,
                "status": ResponseStatus.draft.value,
                "model_name": model_name,
            },
        )
        await self._audit(ticket_id, action, actor, {})
        await self.conn.commit()
        return await self.get_ticket(ticket_id)

    async def approve_draft(
        self, ticket_id: uuid.UUID, actor: Actor = Actor.api
    ) -> TicketDetail:
        row = await self._load_ticket(ticket_id)
        if row is None:
            raise TicketNotFoundError(ticket_id)
        latest = await self.conn.execute(
            """
            SELECT id FROM ticket_responses
            WHERE ticket_id = %(ticket_id)s
            ORDER BY created_at DESC
            LIMIT 1
            """,
            {"ticket_id": ticket_id},
        )
        latest_row = await latest.fetchone()
        if latest_row is None:
            raise ValueError("ticket has no draft to approve")
        await self.conn.execute(
            "UPDATE ticket_responses SET status = %(status)s WHERE id = %(id)s",
            {"status": ResponseStatus.approved.value, "id": latest_row["id"]},
        )
        await self.conn.execute(
            "UPDATE tickets SET updated_at = NOW() WHERE id = %(id)s",
            {"id": ticket_id},
        )
        await self._audit(
            ticket_id, "draft_approve", actor, {"response_id": str(latest_row["id"])}
        )
        await self.conn.commit()
        return await self.get_ticket(ticket_id)

    async def stats(self) -> StatsResponse:
        by_category = {c.value: 0 for c in Category}
        by_status = {s.value: 0 for s in TicketStatus}
        cat = await self.conn.execute(
            "SELECT category, COUNT(*) AS n FROM tickets GROUP BY category"
        )
        for row in await cat.fetchall():
            by_category[str(row["category"])] = int(row["n"])
        st = await self.conn.execute(
            "SELECT status, COUNT(*) AS n FROM tickets GROUP BY status"
        )
        for row in await st.fetchall():
            by_status[str(row["status"])] = int(row["n"])
        return StatsResponse(
            by_category=by_category,
            by_status=by_status,
            total=sum(by_status.values()),
        )

    async def get_user_profile(
        self, *, email: str | None = None, user_id: uuid.UUID | None = None
    ):
        user = await self._get_user(email=email, user_id=user_id)
        count = await self.conn.execute(
            "SELECT COUNT(*) AS n FROM tickets WHERE user_id = %(user_id)s",
            {"user_id": user["id"]},
        )
        n = int((await count.fetchone())["n"])
        return {"user": self._user_out(user).model_dump(mode="json"), "ticket_count": n}

    async def ticket_history(
        self, *, email: str | None = None, user_id: uuid.UUID | None = None
    ):
        user = await self._get_user(email=email, user_id=user_id)
        result = await self.conn.execute(
            """
            SELECT t.*, u.name AS customer_name, u.email AS customer_email
            FROM tickets t
            JOIN users u ON u.id = t.user_id
            WHERE t.user_id = %(user_id)s
            ORDER BY t.created_at DESC
            """,
            {"user_id": user["id"]},
        )
        rows = await result.fetchall()
        return {
            "user": self._user_out(user).model_dump(mode="json"),
            "tickets": [self._to_summary(t).model_dump(mode="json") for t in rows],
        }

    async def _upsert_user(self, *, email: str, name: str) -> dict[str, Any]:
        existing = await self.conn.execute(
            "SELECT * FROM users WHERE email = %(email)s", {"email": email}
        )
        user = await existing.fetchone()
        if user is None:
            user_id = uuid.uuid4()
            created = await self.conn.execute(
                """
                INSERT INTO users (id, email, name)
                VALUES (%(id)s, %(email)s, %(name)s)
                RETURNING *
                """,
                {"id": user_id, "email": email, "name": name},
            )
            return await created.fetchone()
        if name and user["name"] != name:
            updated = await self.conn.execute(
                "UPDATE users SET name = %(name)s WHERE id = %(id)s RETURNING *",
                {"name": name, "id": user["id"]},
            )
            return await updated.fetchone()
        return user

    async def _get_user(
        self, *, email: str | None, user_id: uuid.UUID | None
    ) -> dict[str, Any]:
        if user_id:
            result = await self.conn.execute(
                "SELECT * FROM users WHERE id = %(id)s", {"id": user_id}
            )
            user = await result.fetchone()
            if user is None:
                raise UserNotFoundError(str(user_id))
            return user
        if email:
            result = await self.conn.execute(
                "SELECT * FROM users WHERE email = %(email)s",
                {"email": email.strip().lower()},
            )
            user = await result.fetchone()
            if user is None:
                raise UserNotFoundError(email)
            return user
        raise ValueError("email or user_id is required")

    async def _load_ticket(self, ticket_id: uuid.UUID) -> dict[str, Any] | None:
        result = await self.conn.execute(
            """
            SELECT t.*, u.name AS customer_name, u.email AS customer_email
            FROM tickets t
            JOIN users u ON u.id = t.user_id
            WHERE t.id = %(id)s
            """,
            {"id": ticket_id},
        )
        return await result.fetchone()

    async def _load_responses(self, ticket_id: uuid.UUID) -> list[dict[str, Any]]:
        result = await self.conn.execute(
            """
            SELECT * FROM ticket_responses
            WHERE ticket_id = %(ticket_id)s
            ORDER BY created_at DESC
            """,
            {"ticket_id": ticket_id},
        )
        return list(await result.fetchall())

    async def _recent_summaries(
        self, limit: int = 5, exclude_id: uuid.UUID | None = None
    ) -> list[SimilarTicket]:
        if exclude_id:
            result = await self.conn.execute(
                """
                SELECT category, summary FROM tickets
                WHERE id <> %(exclude_id)s
                ORDER BY created_at DESC
                LIMIT %(limit)s
                """,
                {"exclude_id": exclude_id, "limit": limit},
            )
        else:
            result = await self.conn.execute(
                """
                SELECT category, summary FROM tickets
                ORDER BY created_at DESC
                LIMIT %(limit)s
                """,
                {"limit": limit},
            )
        rows = await result.fetchall()
        return [SimilarTicket(category=Category(r["category"]), summary=r["summary"]) for r in rows]

    async def _audit(
        self, ticket_id: uuid.UUID, action: str, actor: Actor, payload: dict
    ) -> None:
        await self.conn.execute(
            """
            INSERT INTO audit_logs (id, ticket_id, action, actor, payload)
            VALUES (%(id)s, %(ticket_id)s, %(action)s, %(actor)s, %(payload)s)
            """,
            {
                "id": uuid.uuid4(),
                "ticket_id": ticket_id,
                "action": action,
                "actor": actor.value,
                "payload": Jsonb(payload),
            },
        )

    def _where(
        self,
        category: Category | None,
        status: TicketStatus | None,
        q: str | None,
    ) -> tuple[str, dict[str, Any]]:
        clauses: list[str] = []
        params: dict[str, Any] = {}
        if category:
            clauses.append("t.category = %(category)s")
            params["category"] = category.value
        if status:
            clauses.append("t.status = %(status)s")
            params["status"] = status.value
        if q and q.strip():
            clauses.append(
                "(t.subject ILIKE %(q)s ESCAPE '\\' OR t.body ILIKE %(q)s ESCAPE '\\')"
            )
            params["q"] = f"%{_escape_like(q.strip())}%"
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        return where, params

    def _user_out(self, user: dict[str, Any]) -> UserOut:
        return UserOut(
            id=user["id"],
            email=user["email"],
            name=user["name"],
            created_at=user["created_at"],
        )

    def _to_summary(self, row: dict[str, Any]) -> TicketSummary:
        return TicketSummary(
            id=row["id"],
            subject=row["subject"],
            category=row["category"],
            priority=row["priority"],
            sentiment=row["sentiment"],
            confidence=row["confidence"],
            status=row["status"],
            summary=row["summary"],
            customer_name=row["customer_name"],
            customer_email=row["customer_email"],
            created_at=row["created_at"],
        )

    def _to_detail(self, row: dict[str, Any], responses: list[dict[str, Any]]) -> TicketDetail:
        parsed = [ResponseOut.model_validate(r) for r in responses]
        return TicketDetail(
            **self._to_summary(row).model_dump(),
            body=row["body"],
            subcategory=row["subcategory"],
            latest_draft=parsed[0] if parsed else None,
            responses=parsed,
        )
