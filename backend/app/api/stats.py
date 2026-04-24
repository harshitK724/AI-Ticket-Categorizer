from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_ticket_service
from app.schemas.stats import StatsResponse
from app.services.tickets import TicketService

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("", response_model=StatsResponse)
async def get_stats(
    service: Annotated[TicketService, Depends(get_ticket_service)],
) -> StatsResponse:
    return await service.stats()
