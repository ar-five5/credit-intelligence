"""FastAPI app entrypoint. Routers are included as they're built out (see HANDOVER.md)."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import applicants, assistant, audit, auth_routes, compliance, model, score
from app.schemas import HealthResponse

settings = get_settings()

app = FastAPI(title="PS2 Credit Risk Assessment API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router)
app.include_router(score.router)
app.include_router(audit.router)
app.include_router(compliance.router)
app.include_router(assistant.router)
app.include_router(applicants.router)
app.include_router(model.router)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        environment=settings.environment,
        vector_backend=settings.vector_backend,
    )
