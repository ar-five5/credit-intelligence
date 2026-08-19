"""Pydantic request/response models. Extended per-router as endpoints are added."""
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    environment: str
    vector_backend: str
