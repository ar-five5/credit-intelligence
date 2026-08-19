"""POST /score — the only entrypoint that produces a risk assessment. Always writes an
immutable audit record alongside the response; the two can never drift apart.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.ml.features import FEATURE_COLUMNS
from app.ml.scorer import score_applicant
from app.models import Applicant, User
from app.schemas import ScoreRequest, ScoreResponse
from app.services.audit_logger import append_audit_record
from app.services.nl_summary import build_nl_summary

router = APIRouter(tags=["score"])


def _resolve_raw_features(payload: ScoreRequest, applicant: Applicant | None) -> dict:
    if payload.features is not None:
        return payload.features.model_dump()
    if applicant is not None:
        return {name: getattr(applicant, name) for name in FEATURE_COLUMNS}
    raise HTTPException(status.HTTP_400_BAD_REQUEST, "Provide applicant_id and/or features")


#creditworthiness-eval
@router.post("/score", response_model=ScoreResponse)
def score(
    payload: ScoreRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ScoreResponse:
    applicant = None
    if payload.applicant_id:
        applicant = db.query(Applicant).filter(Applicant.applicant_id == payload.applicant_id).first()
        if applicant is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Unknown applicant_id: {payload.applicant_id}")

    raw_features = _resolve_raw_features(payload, applicant)
    try:
        result = score_applicant(raw_features)
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    nl_summary = build_nl_summary(result["risk_score"], result["decision"], result["contributions"])
    protected_group = applicant.region if applicant else (payload.region or "unknown")
    applicant_id = payload.applicant_id or "MANUAL-ENTRY"

    record = append_audit_record(
        db,
        applicant_id=applicant_id,
        actor_user_id=user.id,
        model_version=result["model_version"],
        feature_values=raw_features,
        risk_score=result["risk_score"],
        decision=result["decision"],
        base_value=result["base_value"],
        shap_contributions=result["contributions"],
        nl_summary=nl_summary,
        protected_group=protected_group,
    )

    return ScoreResponse(
        applicant_id=applicant_id,
        model_version=result["model_version"],
        risk_score=result["risk_score"],
        decision=result["decision"],
        base_value=result["base_value"],
        contributions=result["contributions"],
        nl_summary=nl_summary,
        audit_id=record.id,
        created_at=record.created_at,
    )
