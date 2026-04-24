from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.db.pg import get_pool

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    try:
        pool = await get_pool()
        async with pool.connection() as conn:
            await conn.execute("SELECT 1")
    except Exception as exc:
        raise HTTPException(status_code=503, detail="database_unavailable") from exc
    return {"status": "ok", "version": settings.app_version}
