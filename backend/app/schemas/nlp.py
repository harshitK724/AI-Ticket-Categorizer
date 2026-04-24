from pydantic import BaseModel, Field

from app.core.enums import Category, Priority, Sentiment


class SimilarTicket(BaseModel):
    category: Category
    summary: str


class NlpResult(BaseModel):
    category: Category
    subcategory: str | None = None
    priority: Priority
    sentiment: Sentiment
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str
    draft_response: str
    rationale: str
