from pydantic import BaseModel


class StatsResponse(BaseModel):
    by_category: dict[str, int]
    by_status: dict[str, int]
    total: int
