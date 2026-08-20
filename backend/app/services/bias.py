"""Fair-lending bias metrics: approval rate and accuracy by protected group (region), and the
disparate-impact ("4/5ths rule") ratio. Also compares the live model against a mitigated variant
that drops the two infra-sensitive proxy features (see app.ml.train.MITIGATED_FEATURE_COLUMNS).
"""
from pathlib import Path

import pandas as pd
from sqlalchemy.orm import Session

from app.config import get_settings
from app.ml.model_registry import get_active_version, get_meta, load_model
from app.ml.scorer import APPROVE_MAX, risk_score_from_proba
from app.models import AuditRecord

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "synthetic_applicants.csv"
FOUR_FIFTHS_THRESHOLD = get_settings().disparate_impact_threshold


#bias-check
def approval_rate_by_group(db: Session) -> dict[str, float]:
    """Live metric — computed from actual assessments recorded in the audit trail."""
    rows = db.query(AuditRecord.protected_group, AuditRecord.decision).all()
    if not rows:
        return {}
    df = pd.DataFrame(rows, columns=["protected_group", "decision"])
    df["approved"] = (df["decision"] == "approve").astype(int)
    return df.groupby("protected_group")["approved"].mean().round(4).to_dict()


#bias-check
def disparate_impact_ratio(rates: dict[str, float]) -> dict:
    if len(rates) < 2:
        return {"ratio": None, "passes_four_fifths_rule": None}
    values = list(rates.values())
    ratio = (min(values) / max(values)) if max(values) > 0 else None
    return {
        "ratio": round(ratio, 4) if ratio is not None else None,
        "passes_four_fifths_rule": ratio is not None and ratio >= FOUR_FIFTHS_THRESHOLD,
    }


#bias-check
def accuracy_by_group(version: str | None = None) -> dict:
    """Static metric from the model's held-out test-set evaluation at training time. Live
    accuracy isn't computable for declined applicants in production (the reject-inference
    problem) — this is the standard, honest way credit models report accuracy by group."""
    meta = get_meta(version or get_active_version())
    return meta["metrics"]["accuracy_by_group"]


#bias-check
def regional_metrics(version: str | None = None) -> dict:
    """Return the held-out regional metrics stored with the active model metadata."""
    metrics = get_meta(version or get_active_version())["metrics"]
    return {
        "approval_rate_by_group": metrics["approval_rate_by_group"],
        "accuracy_by_group": metrics["accuracy_by_group"],
        "default_recall_by_group": metrics["default_recall_by_group"],
        "false_rejection_rate_by_group": metrics["false_rejection_rate_by_group"],
    }


#bias-check
def mitigation_comparison() -> dict:
    """Re-scores the full synthetic population with the baseline vs. mitigated model to show a
    real, reproducible before/after disparate-impact comparison (not a live audit-log metric)."""
    df = pd.read_csv(DATA_PATH)
    comparison = {}
    for version in (get_active_version(), "v1-mitigated"):
        meta = get_meta(version)
        cols = meta["feature_list"]
        model = load_model(version)
        risk_score = risk_score_from_proba(model.predict_proba(df[cols].values)[:, 1])
        approved = pd.Series((risk_score < APPROVE_MAX).astype(int), index=df.index)
        rates = approved.groupby(df["region"]).mean().round(4).to_dict()
        comparison[version] = {
            "approval_rate_by_group": rates,
            "disparate_impact": disparate_impact_ratio(rates),
            "features_used": cols,
        }
    return comparison
