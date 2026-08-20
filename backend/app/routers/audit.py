"""GET /audit, /audit/{id}, POST /audit/{id}/re-explain, GET /audit/verify-chain.
Read-only over the append-only audit trail — see services/audit_logger.py for the write path.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.ml.explainer import explain_prediction
from app.ml.features import build_feature_vector
from app.ml.model_registry import load_model
from app.ml.scorer import risk_score_from_proba
from app.models import AuditRecord, User
from app.schemas import (
    AuditListResponse, AuditRecordDetail, AuditRecordSummary, ReExplainResponse, VerifyChainResponse,
)
from app.services.audit_logger import verify_chain
from app.services.nl_summary import build_nl_summary

router = APIRouter(prefix="/audit", tags=["audit"])


def _to_detail(record: AuditRecord) -> AuditRecordDetail:
    return AuditRecordDetail(
        id=record.id, applicant_id=record.applicant_id, created_at=record.created_at,
        model_version=record.model_version, risk_score=record.risk_score, decision=record.decision,
        protected_group=record.protected_group, actor_user_id=record.actor_user_id,
        feature_values=record.feature_values, base_value=record.base_value,
        contributions=record.shap_contributions, nl_summary=record.nl_summary,
        prev_hash=record.prev_hash, record_hash=record.record_hash,
    )


#audit-logger
@router.get("", response_model=AuditListResponse)
def list_audit_records(
    applicant_id: str | None = None,
    decision: str | None = None,
    region: str | None = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AuditListResponse:
    query = db.query(AuditRecord)
    if applicant_id:
        query = query.filter(AuditRecord.applicant_id.ilike(f"%{applicant_id}%"))
    if decision:
        query = query.filter(AuditRecord.decision == decision)
    if region:
        query = query.filter(AuditRecord.protected_group == region)

    total = query.count()
    rows = query.order_by(AuditRecord.id.desc()).offset(offset).limit(limit).all()
    return AuditListResponse(total=total, records=[
        AuditRecordSummary(
            id=r.id, applicant_id=r.applicant_id, created_at=r.created_at,
            model_version=r.model_version, risk_score=r.risk_score, decision=r.decision,
            protected_group=r.protected_group,
        ) for r in rows
    ])


#audit-logger
@router.get("/verify-chain", response_model=VerifyChainResponse)
def get_verify_chain(
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
) -> VerifyChainResponse:
    result = verify_chain(db)
    count = db.query(AuditRecord).count()
    return VerifyChainResponse(records_checked=count, **result)


#audit-logger
@router.get("/{audit_id}", response_model=AuditRecordDetail)
def get_audit_record(
    audit_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user),
) -> AuditRecordDetail:
    record = db.get(AuditRecord, audit_id)
    if record is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No audit record with id={audit_id}")
    return _to_detail(record)


#model-versioning
@router.post("/{audit_id}/re-explain", response_model=ReExplainResponse)
def re_explain(
    audit_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user),
) -> ReExplainResponse:
    """Reproduces a past decision from the model VERSION and inputs stored at decision time —
    answers the regulator's question: 'justify a decision you made months ago.'"""
    record = db.get(AuditRecord, audit_id)
    if record is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No audit record with id={audit_id}")

    feature_vector = build_feature_vector(record.feature_values)
    model = load_model(record.model_version)
    risk_score = risk_score_from_proba(float(model.predict_proba(feature_vector.reshape(1, -1))[0, 1]))
    explanation = explain_prediction(record.model_version, feature_vector)
    nl_summary = build_nl_summary(risk_score, record.decision, explanation["contributions"])

    matches = (
        abs(risk_score - record.risk_score) < 1e-6
        and abs(explanation["base_value"] - record.base_value) < 1e-6
    )

    return ReExplainResponse(
        audit_id=audit_id,
        stored=_to_detail(record),
        recomputed_risk_score=risk_score,
        recomputed_base_value=explanation["base_value"],
        recomputed_contributions=explanation["contributions"],
        recomputed_nl_summary=nl_summary,
        matches_stored_record=matches,
    )
