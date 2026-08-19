"""FastAPI app entrypoint. Routers are included as they're built out (see HANDOVER.md)."""
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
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


#database-health
@app.get("/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)) -> HealthResponse:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return HealthResponse(status="ok", environment=settings.environment, vector_backend=settings.vector_backend)
