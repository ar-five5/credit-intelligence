"""ORM tables. Schema mirrors docs/data-schema.md — keep both in sync."""
from datetime import datetime, timezone

from sqlalchemy import Boolean, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)  # officer|compliance|admin
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)


class Applicant(Base):
    __tablename__ = "applicants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    applicant_id: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    region: Mapped[str] = mapped_column(String(32), nullable=False)  # protected attribute

    mobile_recharge_freq: Mapped[float] = mapped_column(Float, nullable=False)
    mobile_recharge_regularity: Mapped[float] = mapped_column(Float, nullable=False)
    utility_bill_timeliness: Mapped[float] = mapped_column(Float, nullable=False)
    upi_txn_count: Mapped[int] = mapped_column(Integer, nullable=False)
    upi_txn_variance: Mapped[float] = mapped_column(Float, nullable=False)
    rent_payment_consistency: Mapped[float] = mapped_column(Float, nullable=False)
    device_app_tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)

    true_label: Mapped[int] = mapped_column(Integer, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)


class AuditRecord(Base):
    """Append-only. No update/delete routes exist against this table — see services/audit_logger.py."""
    __tablename__ = "audit_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    applicant_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    # Stored as ISO-8601 text (not DateTime) so the exact string that was hashed at insert time
    # round-trips byte-for-byte on read — a native DateTime column can reformat on re-fetch
    # (precision/tz differences across SQLite vs Postgres), which would break hash verification
    # on legitimate, untampered records. ISO-8601 strings still sort chronologically.
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    actor_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    model_version: Mapped[str] = mapped_column(String(16), nullable=False)

    feature_values: Mapped[dict] = mapped_column(JSON, nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    decision: Mapped[str] = mapped_column(String(16), nullable=False)  # approve|review|decline
    base_value: Mapped[float] = mapped_column(Float, nullable=False)
    shap_contributions: Mapped[list] = mapped_column(JSON, nullable=False)
    nl_summary: Mapped[str] = mapped_column(Text, nullable=False)
    protected_group: Mapped[str] = mapped_column(String(32), nullable=False)

    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)


class ModelVersion(Base):
    __tablename__ = "model_versions"

    version: Mapped[str] = mapped_column(String(16), primary_key=True)
    trained_at: Mapped[datetime] = mapped_column(default=_utcnow)
    feature_list: Mapped[list] = mapped_column(JSON, nullable=False)
    metrics: Mapped[dict] = mapped_column(JSON, nullable=False)
    drift_baseline: Mapped[dict] = mapped_column(JSON, nullable=False)
    artifact_path: Mapped[str] = mapped_column(String(256), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class PolicyDoc(Base):
    """RAG corpus for the credit-policy assistant. Isolated from the scoring path."""
    __tablename__ = "policy_docs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    # JSON (not ARRAY) — portable across Postgres and SQLite; embeddings are consumed in Python
    # (VECTOR_BACKEND=pg_cosine), so no DB-side vector column type is needed.
    embedding: Mapped[list] = mapped_column(JSON, nullable=False)
