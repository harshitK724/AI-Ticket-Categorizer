import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.core.config import settings
from app.core.enums import (
    Category,
    Priority,
    ResponseSource,
    ResponseStatus,
    Sentiment,
    TicketStatus,
)


class TicketCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    subject: str = Field(min_length=1, max_length=settings.max_subject_length)
    body: str = Field(min_length=1, max_length=settings.max_body_length)


class TicketStatusUpdate(BaseModel):
    status: TicketStatus


class DraftUpdateRequest(BaseModel):
    text: str | None = Field(default=None, max_length=settings.max_body_length)
    regenerate: bool = False


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    name: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ResponseOut(BaseModel):
    id: uuid.UUID
    draft_text: str
    source: ResponseSource
    status: ResponseStatus
    model_name: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TicketSummary(BaseModel):
    id: uuid.UUID
    subject: str
    category: Category
    priority: Priority
    sentiment: Sentiment
    confidence: float
    status: TicketStatus
    summary: str
    customer_name: str
    customer_email: str
    created_at: datetime


class TicketDetail(TicketSummary):
    body: str
    subcategory: str | None
    latest_draft: ResponseOut | None
    responses: list[ResponseOut] = []


class TicketListResponse(BaseModel):
    items: list[TicketSummary]
    total: int
    limit: int
    offset: int
