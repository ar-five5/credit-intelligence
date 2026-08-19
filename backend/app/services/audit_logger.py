"""Append-only, hash-chained audit trail. No update/delete function exists here on purpose —
regulatory defensibility depends on every assessment being permanently and verifiably recorded.
"""
import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import AuditRecord

GENESIS_HASH = "0" * 64
_HASHED_FIELDS = (
    "applicant_id", "created_at", "actor_user_id", "model_version", "feature_values",
    "risk_score", "decision", "base_value", "shap_contributions", "nl_summary", "protected_group",
)


def _canonical_payload(fields: dict) -> str:
    return json.dumps({k: fields[k] for k in _HASHED_FIELDS}, sort_keys=True, default=str)


def _compute_hash(fields: dict, prev_hash: str) -> str:
    return hashlib.sha256((_canonical_payload(fields) + prev_hash).encode("utf-8")).hexdigest()


def _last_hash(db: Session) -> str:
    last = db.query(AuditRecord).order_by(AuditRecord.id.desc()).first()
    return last.record_hash if last else GENESIS_HASH


#audit-logger
def append_audit_record(
    db: Session, *, applicant_id: str, actor_user_id: int, model_version: str,
    feature_values: dict, risk_score: float, decision: str, base_value: float,
    shap_contributions: list, nl_summary: str, protected_group: str,
    created_at: str | None = None,
) -> AuditRecord:
    """`created_at` is normally left as None (stamped as "now"). Seeding scripts may pass a
    backdated ISO-8601 string to simulate historical demo data — the record is still written
    through this one sanctioned path, so the hash chain covers it identically."""
    fields = {
        "applicant_id": applicant_id,
        "created_at": created_at or datetime.now(timezone.utc).isoformat(),
        "actor_user_id": actor_user_id,
        "model_version": model_version,
        "feature_values": feature_values,
        "risk_score": risk_score,
        "decision": decision,
        "base_value": base_value,
        "shap_contributions": shap_contributions,
        "nl_summary": nl_summary,
        "protected_group": protected_group,
    }
    prev_hash = _last_hash(db)
    record = AuditRecord(**fields, prev_hash=prev_hash, record_hash=_compute_hash(fields, prev_hash))
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


#audit-logger
def verify_chain(db: Session) -> dict:
    """Walks every record in insertion order and recomputes hashes. Any mismatch means either
    a record's content was altered after the fact, or the chain linkage was broken."""
    expected_prev = GENESIS_HASH
    for record in db.query(AuditRecord).order_by(AuditRecord.id.asc()).all():
        if record.prev_hash != expected_prev:
            return {"valid": False, "broken_at_id": record.id, "reason": "prev_hash link mismatch"}
        fields = {k: getattr(record, k) for k in _HASHED_FIELDS}
        if _compute_hash(fields, record.prev_hash) != record.record_hash:
            return {"valid": False, "broken_at_id": record.id, "reason": "record content does not match its hash (tampered)"}
        expected_prev = record.record_hash
    return {"valid": True, "broken_at_id": None, "reason": None}
