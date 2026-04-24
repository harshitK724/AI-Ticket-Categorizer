from __future__ import annotations

import logging
import time

from app.core.config import settings
from app.core.enums import Category, Priority, Sentiment
from app.schemas.nlp import NlpResult, SimilarTicket

logger = logging.getLogger(__name__)

ALLOWED_CATEGORIES = ", ".join(c.value for c in Category)


def _keyword_category(text: str) -> Category:
    lowered = text.lower()
    rules: list[tuple[tuple[str, ...], Category]] = [
        (("invoice", "refund", "charge", "payment", "billing", "subscription"), Category.billing),
        (("crash", "bug", "error", "broken", "exception", "500"), Category.bug_report),
        (("feature", "would be nice", "please add", "wishlist"), Category.feature_request),
        (("password", "login", "locked out", "2fa", "sign in", "account"), Category.account_access),
        (("slow", "timeout", "install", "how do i", "setup", "wifi"), Category.technical_support),
    ]
    for words, category in rules:
        if any(word in lowered for word in words):
            return category
    return Category.other


def mock_classify(subject: str, body: str) -> NlpResult:
    category = _keyword_category(f"{subject} {body}")
    priority = Priority.high if any(
        w in body.lower() for w in ("urgent", "asap", "immediately", "down")
    ) else Priority.medium
    sentiment = Sentiment.frustrated if any(
        w in body.lower() for w in ("angry", "frustrated", "unacceptable", "worst")
    ) else Sentiment.neutral
    confidence = 0.86 if category != Category.other else 0.55
    summary = f"{category.value.replace('_', ' ').title()} issue: {subject.strip()[:120]}"
    draft = (
        f"Hi,\n\nThanks for reaching out about \"{subject.strip()}\". "
        f"We've logged this as a {category.value.replace('_', ' ')} request and a teammate "
        "will follow up shortly. If you have screenshots or extra detail, reply to this thread.\n\n"
        "Best regards,\nSupport"
    )
    return NlpResult(
        category=category,
        subcategory=None,
        priority=priority,
        sentiment=sentiment,
        confidence=confidence,
        summary=summary,
        draft_response=draft,
        rationale="Deterministic mock classifier (keyword rules).",
    )


class NlpService:
    def __init__(self, force_mock: bool | None = None) -> None:
        self.force_mock = settings.use_mock_nlp if force_mock is None else force_mock

    async def classify_and_draft(
        self,
        subject: str,
        body: str,
        similar: list[SimilarTicket] | None = None,
    ) -> NlpResult:
        if self.force_mock:
            logger.info("nlp_classify mode=mock subject_len=%s body_len=%s", len(subject), len(body))
            return mock_classify(subject, body)
        return await self._classify_live(subject, body, similar or [])

    async def _classify_live(
        self,
        subject: str,
        body: str,
        similar: list[SimilarTicket],
    ) -> NlpResult:
        from openai import AsyncOpenAI

        similar_block = "\n".join(
            f"- [{item.category.value}] {item.summary}" for item in similar
        ) or "(none)"
        system = (
            "You are a support triage assistant. Classify the ticket into exactly one category "
            f"from this list: {ALLOWED_CATEGORIES}. "
            "Draft a short, empathetic, accurate reply. Do not invent refunds, legal promises, "
            "or technical fixes that are not supported by the ticket text. "
            "confidence is your certainty from 0 to 1. rationale is internal only."
        )
        user = (
            f"Subject: {subject}\n\n"
            f"Body:\n{body}\n\n"
            f"Recent related ticket summaries:\n{similar_block}"
        )
        client = AsyncOpenAI(api_key=settings.openai_api_key, timeout=30.0, max_retries=2)
        started = time.perf_counter()
        completion = await client.chat.completions.parse(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format=NlpResult,
            temperature=0.2,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        parsed = completion.choices[0].message.parsed
        if parsed is None:
            logger.warning("nlp_classify empty_parse fallback=mock")
            return mock_classify(subject, body)
        logger.info(
            "nlp_classify mode=live",
            extra={"model": settings.openai_model, "latency_ms": latency_ms},
        )
        return parsed
