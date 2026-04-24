from enum import StrEnum


class Category(StrEnum):
    billing = "billing"
    bug_report = "bug_report"
    feature_request = "feature_request"
    account_access = "account_access"
    technical_support = "technical_support"
    other = "other"


class Priority(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"
    urgent = "urgent"


class Sentiment(StrEnum):
    frustrated = "frustrated"
    neutral = "neutral"
    positive = "positive"


class TicketStatus(StrEnum):
    open = "open"
    pending_review = "pending_review"
    resolved = "resolved"


class ResponseSource(StrEnum):
    llm = "llm"
    human = "human"


class ResponseStatus(StrEnum):
    draft = "draft"
    approved = "approved"


class Actor(StrEnum):
    api = "api"
    mcp = "mcp"
    dashboard = "dashboard"
    system = "system"
