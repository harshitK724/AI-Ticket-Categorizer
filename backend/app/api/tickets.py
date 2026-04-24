import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.enums import Actor, Category, TicketStatus
from app.schemas.ticket import (
    DraftUpdateRequest,
    TicketCreate,
    TicketDetail,
    TicketListResponse,
    TicketStatusUpdate,
)
from app.api.deps import get_ticket_service, parse_actor
from app.services.tickets import TicketNotFoundError, TicketService

router = APIRouter(prefix="/api/tickets", tags=["tickets"])


def _http_not_found(exc: TicketNotFoundError) -> HTTPException:
    return HTTPException(status_code=404, detail=str(exc))


@router.post("", response_model=TicketDetail)
async def create_ticket(
    payload: TicketCreate,
    service: Annotated[TicketService, Depends(get_ticket_service)],
    actor: Annotated[Actor, Depends(parse_actor)],
) -> TicketDetail:
    return await service.ingest(
        name=payload.name,
        email=str(payload.email),
        subject=payload.subject,
        body=payload.body,
        actor=actor,
    )


@router.get("", response_model=TicketListResponse)
async def list_tickets(
    service: Annotated[TicketService, Depends(get_ticket_service)],
    category: Category | None = None,
    status: TicketStatus | None = None,
    q: str | None = Query(default=None, max_length=200),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> TicketListResponse:
    return await service.list_tickets(
        category=category, status=status, q=q, limit=limit, offset=offset
    )


@router.get("/{ticket_id}", response_model=TicketDetail)
async def get_ticket(
    ticket_id: uuid.UUID,
    service: Annotated[TicketService, Depends(get_ticket_service)],
) -> TicketDetail:
    try:
        return await service.get_ticket(ticket_id)
    except TicketNotFoundError as exc:
        raise _http_not_found(exc) from exc


@router.patch("/{ticket_id}", response_model=TicketDetail)
async def update_ticket(
    ticket_id: uuid.UUID,
    payload: TicketStatusUpdate,
    service: Annotated[TicketService, Depends(get_ticket_service)],
    actor: Annotated[Actor, Depends(parse_actor)],
) -> TicketDetail:
    try:
        return await service.update_status(ticket_id, payload.status, actor=actor)
    except TicketNotFoundError as exc:
        raise _http_not_found(exc) from exc


@router.post("/{ticket_id}/draft", response_model=TicketDetail)
async def update_draft(
    ticket_id: uuid.UUID,
    payload: DraftUpdateRequest,
    service: Annotated[TicketService, Depends(get_ticket_service)],
    actor: Annotated[Actor, Depends(parse_actor)],
) -> TicketDetail:
    try:
        return await service.revise_draft(
            ticket_id, text=payload.text, regenerate=payload.regenerate, actor=actor
        )
    except TicketNotFoundError as exc:
        raise _http_not_found(exc) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/{ticket_id}/approve", response_model=TicketDetail)
async def approve_draft(
    ticket_id: uuid.UUID,
    service: Annotated[TicketService, Depends(get_ticket_service)],
    actor: Annotated[Actor, Depends(parse_actor)],
) -> TicketDetail:
    try:
        return await service.approve_draft(ticket_id, actor=actor)
    except TicketNotFoundError as exc:
        raise _http_not_found(exc) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
