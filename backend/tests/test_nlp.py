from app.core.enums import Category
from app.services.nlp import NlpService, mock_classify


def test_mock_billing():
    result = mock_classify("Double charge", "I was billed twice on my invoice.")
    assert result.category == Category.billing
    assert 0 <= result.confidence <= 1
    assert result.draft_response


def test_mock_bug():
    result = mock_classify("Crash", "The app throws a 500 error on save.")
    assert result.category == Category.bug_report


def test_mock_other_low_confidence():
    result = mock_classify("Hello", "Just saying hi to the team.")
    assert result.category == Category.other
    assert result.confidence < 0.7


async def test_service_force_mock():
    svc = NlpService(force_mock=True)
    result = await svc.classify_and_draft("Refund please", "Please refund this charge.")
    assert result.category == Category.billing
