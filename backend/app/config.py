"""Centralized settings, loaded from environment variables (.env in dev). No secrets in code."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str
    jwt_secret: str
    jwt_expire_minutes: int = 120
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-5"
    vector_backend: str = "pg_cosine"  # current backend; pgvector requires a future implementation
    cors_origins: str = "http://localhost:5173"
    environment: str = "development"

    # Score approval cutoffs: risk_score < approve_max -> approve; < review_max -> review; else decline.
    approve_max_threshold: float = 0.35
    review_max_threshold: float = 0.60
    # Fair-lending disparate-impact ("4/5ths rule") minimum passing ratio.
    disparate_impact_threshold: float = 0.8
    # PSI drift severity cutoffs: below moderate -> stable; below significant -> moderate; else significant.
    drift_psi_moderate_threshold: float = 0.1
    drift_psi_significant_threshold: float = 0.25

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
