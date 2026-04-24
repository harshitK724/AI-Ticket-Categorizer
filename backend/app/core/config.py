from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]
BACKEND = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(ROOT / ".env", BACKEND / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql://tickets:tickets@127.0.0.1:5432/tickets"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    confidence_threshold: float = 0.7
    nlp_mode: str = "mock"
    cors_origins: str = "http://localhost:5173"
    app_version: str = "0.1.0"
    max_subject_length: int = 500
    max_body_length: int = 20_000
    host: str = "127.0.0.1"
    port: int = 8000

    @property
    def cors_origin_list(self) -> list[str]:
        return [part.strip() for part in self.cors_origins.split(",") if part.strip()]

    @property
    def use_mock_nlp(self) -> bool:
        mode = (self.nlp_mode or "").strip().lower()
        if mode == "mock":
            return True
        if mode == "live":
            return not bool(self.openai_api_key)
        return not bool(self.openai_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
