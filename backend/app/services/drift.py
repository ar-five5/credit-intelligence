"""Population Stability Index (PSI) drift monitoring — compares audit-log feature distributions
against the training-time baseline stored in the active model's metadata (model_versions.drift_baseline).
"""
import math

import numpy as np
from sqlalchemy.orm import Session

from app.config import get_settings
from app.ml.model_registry import get_active_version, get_meta
from app.models import AuditRecord

EPSILON = 1e-4


def _psi(baseline_freqs: list[float], current_values: list[float], bin_edges: list[float]) -> float:
    if not current_values:
        return 0.0
    clipped = np.clip(current_values, bin_edges[0], bin_edges[-1])
    counts, _ = np.histogram(clipped, bins=bin_edges)
    total = counts.sum()
    if total == 0:
        return 0.0
    current_freqs = counts / total
    psi = 0.0
    for expected, actual in zip(baseline_freqs, current_freqs):
        e, a = max(float(expected), EPSILON), max(float(actual), EPSILON)
        psi += (a - e) * math.log(a / e)
    return float(psi)


def psi_severity(value: float) -> str:
    settings = get_settings()
    if value < settings.drift_psi_moderate_threshold:
        return "stable"
    if value < settings.drift_psi_significant_threshold:
        return "moderate"
    return "significant"


#feature-drift
def latest_psi_by_feature(db: Session, version: str | None = None, limit: int = 200) -> dict[str, dict]:
    """PSI of the most recent `limit` audit records' features vs. the training baseline."""
    meta = get_meta(version or get_active_version())
    baseline = meta["drift_baseline"]
    recent = db.query(AuditRecord.feature_values).order_by(AuditRecord.id.desc()).limit(limit).all()

    result = {}
    for feature, base in baseline.items():
        values = [row[0].get(feature) for row in recent if row[0].get(feature) is not None]
        psi = round(_psi(base["frequencies"], values, base["bin_edges"]), 4)
        result[feature] = {"psi": psi, "severity": psi_severity(psi), "n": len(values)}
    return result


#feature-drift
def psi_time_series(db: Session, feature: str, version: str | None = None, n_buckets: int = 6) -> list[dict]:
    """Buckets all audit records chronologically into n_buckets groups and computes PSI per
    bucket for one feature — powers the "drift over time" line chart."""
    meta = get_meta(version or get_active_version())
    baseline = meta["drift_baseline"].get(feature)
    if baseline is None:
        return []

    rows = db.query(AuditRecord.created_at, AuditRecord.feature_values).order_by(AuditRecord.created_at.asc()).all()
    if not rows:
        return []

    bucket_size = max(1, math.ceil(len(rows) / n_buckets))
    series = []
    for i in range(0, len(rows), bucket_size):
        chunk = rows[i:i + bucket_size]
        values = [r.feature_values.get(feature) for r in chunk if r.feature_values.get(feature) is not None]
        psi = round(_psi(baseline["frequencies"], values, baseline["bin_edges"]), 4)
        series.append({
            "period_start": chunk[0].created_at,
            "period_end": chunk[-1].created_at,
            "psi": psi,
            "severity": psi_severity(psi),
            "n": len(chunk),
        })
    return series
