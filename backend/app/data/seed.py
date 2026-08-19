"""Loads synthetic applicants, seeded demo users, the policy corpus (with embeddings), model
version metadata, and simulated historical audit records into the database. Idempotent — safe
to re-run; each section skips if already populated.

Run: python -m app.data.seed
"""
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from app.auth import hash_password
from app.data.policy_documents import SYNTHETIC_POLICY_DOCS
from app.db import Base, SessionLocal, engine
from app.ml.features import FEATURE_COLUMNS
from app.ml.model_registry import list_versions
from app.ml.scorer import score_applicant
from app.models import Applicant, AuditRecord, ModelVersion, PolicyDoc, User
from app.services.audit_logger import append_audit_record
from app.services.embeddings import embed_texts
from app.services.nl_summary import build_nl_summary

DATA_PATH = Path(__file__).resolve().parent / "synthetic_applicants.csv"
SEEDED_USERS = [
    ("officer1", "Officer@123", "officer"),
    ("compliance1", "Compliance@123", "compliance"),
    ("admin1", "Admin@123", "admin"),
]
N_HISTORICAL_RECORDS = 10_000  # full synthetic population, so the live audit log matches the
# full-population bias audit exactly (a smaller subset introduces sampling noise on the
# disparate-impact ratio, which is confusing to reconcile with services.bias.mitigation_comparison)
HISTORY_DAYS = 90


#creditworthiness-eval
def _seed_users(db) -> User:
    """Returns the officer user (used as the acting user for simulated historical records)."""
    officer = None
    for username, password, role in SEEDED_USERS:
        user = db.query(User).filter(User.username == username).first()
        if user is None:
            user = User(username=username, password_hash=hash_password(password), role=role)
            db.add(user)
            db.flush()
        if role == "officer":
            officer = user
    db.commit()
    return officer


#alternative-data-aggregation
def _seed_applicants(db, df: pd.DataFrame) -> None:
    existing_ids = {row[0] for row in db.query(Applicant.applicant_id).all()}
    for _, row in df[~df["applicant_id"].isin(existing_ids)].iterrows():
        db.add(Applicant(
            applicant_id=row["applicant_id"], region=row["region"],
            **{c: row[c] for c in FEATURE_COLUMNS},
            true_label=int(row["true_label"]), is_synthetic=True,
        ))
    db.commit()


def _seed_policy_docs(db) -> None:
    if db.query(PolicyDoc).count() > 0:
        return
    vectors = embed_texts([d["chunk_text"] for d in SYNTHETIC_POLICY_DOCS])
    for doc, vector in zip(SYNTHETIC_POLICY_DOCS, vectors):
        db.add(PolicyDoc(title=doc["title"], chunk_text=doc["chunk_text"], embedding=vector))
    db.commit()


#model-versioning
def _sync_model_versions(db) -> None:
    for meta in list_versions():
        if db.get(ModelVersion, meta["version"]) is None:
            db.add(ModelVersion(
                version=meta["version"], trained_at=datetime.fromisoformat(meta["trained_at"]),
                feature_list=meta["feature_list"], metrics=meta["metrics"],
                drift_baseline=meta["drift_baseline"], artifact_path=meta["artifact_path"],
                is_active=meta["is_active"],
            ))
    db.commit()


#audit-logger
def _seed_historical_audit_records(db, df: pd.DataFrame, actor_user_id: int) -> None:
    """Backdates simulated assessments across the last HISTORY_DAYS so the audit log and
    compliance dashboard have real, SHAP-scored data on day one — not hardcoded numbers."""
    sample = df.sample(n=min(N_HISTORICAL_RECORDS, len(df)), random_state=7).reset_index(drop=True)
    now = datetime.now(timezone.utc)
    timestamps = sorted(
        now - timedelta(days=random.uniform(0, HISTORY_DAYS), seconds=random.randint(0, 86_400))
        for _ in range(len(sample))
    )

    for (_, row), backdated in zip(sample.iterrows(), timestamps):
        raw_features = {c: row[c] for c in FEATURE_COLUMNS}
        result = score_applicant(raw_features)
        nl_summary = build_nl_summary(result["risk_score"], result["decision"], result["contributions"])
        append_audit_record(
            db, applicant_id=row["applicant_id"], actor_user_id=actor_user_id,
            model_version=result["model_version"], feature_values=raw_features,
            risk_score=result["risk_score"], decision=result["decision"],
            base_value=result["base_value"], shap_contributions=result["contributions"],
            nl_summary=nl_summary, protected_group=row["region"], created_at=backdated.isoformat(),
        )


def main() -> None:
    Base.metadata.create_all(engine)
    df = pd.read_csv(DATA_PATH)

    db = SessionLocal()
    try:
        officer = _seed_users(db)
        _seed_applicants(db, df)
        _seed_policy_docs(db)
        _sync_model_versions(db)
        if db.query(AuditRecord).count() == 0:
            print(f"Seeding {min(N_HISTORICAL_RECORDS, len(df))} simulated historical audit records...")
            _seed_historical_audit_records(db, df, officer.id)
        print("Seed complete:")
        print(f"  users={db.query(User).count()} applicants={db.query(Applicant).count()} "
              f"policy_docs={db.query(PolicyDoc).count()} model_versions={db.query(ModelVersion).count()} "
              f"audit_records={db.query(AuditRecord).count()}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
