from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.api.stats import router as stats_router
from app.api.tickets import router as tickets_router
from app.core.config import settings
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(
        title="AI Ticket Categorizer",
        version=settings.app_version,
        description="NLP triage API for support tickets. Agents use the MCP stdio server.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["*"],
    )
    app.include_router(health_router)
    app.include_router(tickets_router)
    app.include_router(stats_router)
    return app


app = create_app()
