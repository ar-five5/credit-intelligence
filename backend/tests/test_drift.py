from pathlib import Path

import pandas as pd

from app.ml.model_registry import get_active_version, get_meta
from app.models import User
from app.services.audit_logger import append_audit_record
from app.services.drift import latest_psi_by_feature, psi_severity, psi_time_series

DATA_PATH = Path(__file__).resolve().parent.parent / "app" / "data" / "synthetic_applicants.csv"


def _make_user(db_session) -> User:
    user = User(username="officer1", password_hash="x", role="officer")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def _seed_feature_values(db_session, user_id, feature_list, feature, value, n, region="north"):
    for i in range(n):
        append_audit_record(
            db_session, applicant_id=f"SYN-DRIFT-{i}", actor_user_id=user_id, model_version="v1",
            feature_values={f: (value if f == feature else 1.0) for f in feature_list},
            risk_score=0.3, decision="approve", base_value=0.4,
            shap_contributions=[], nl_summary="test", protected_group=region,
        )


def test_psi_severity_thresholds():
    assert psi_severity(0.05) == "stable"
    assert psi_severity(0.15) == "moderate"
    assert psi_severity(0.30) == "significant"


def test_latest_psi_near_zero_when_sampled_from_training_population(db_session):
    """Feeding a fresh sample from the SAME population used for the baseline should show ~no drift."""
    user = _make_user(db_session)
    meta = get_meta(get_active_version())
    feature = meta["feature_list"][0]
    df = pd.read_csv(DATA_PATH)
    sample = df[feature].sample(n=150, random_state=1).tolist()

    for i, value in enumerate(sample):
        append_audit_record(
            db_session, applicant_id=f"SYN-DRIFT-{i}", actor_user_id=user.id, model_version="v1",
            feature_values={f: (value if f == feature else 1.0) for f in meta["feature_list"]},
            risk_score=0.3, decision="approve", base_value=0.4,
            shap_contributions=[], nl_summary="test", protected_group="north",
        )

    result = latest_psi_by_feature(db_session, limit=200)
    assert result[feature]["psi"] < 0.1
    assert result[feature]["severity"] == "stable"


def test_latest_psi_high_when_values_concentrated_at_extreme(db_session):
    """Concentrating all mass in one bin far from the spread-out baseline should show real drift."""
    user = _make_user(db_session)
    meta = get_meta(get_active_version())
    feature = meta["feature_list"][0]
    edges = meta["drift_baseline"][feature]["bin_edges"]

    _seed_feature_values(db_session, user.id, meta["feature_list"], feature, edges[-1], n=30)

    result = latest_psi_by_feature(db_session)
    assert result[feature]["psi"] > 0.25
    assert result[feature]["severity"] == "significant"


def test_psi_time_series_buckets_all_records(db_session):
    user = _make_user(db_session)
    meta = get_meta(get_active_version())
    feature = meta["feature_list"][0]

    _seed_feature_values(db_session, user.id, meta["feature_list"], feature, 1.0, n=12)

    series = psi_time_series(db_session, feature, n_buckets=4)
    assert len(series) <= 4
    assert sum(bucket["n"] for bucket in series) == 12


def test_psi_time_series_unknown_feature_returns_empty(db_session):
    assert psi_time_series(db_session, "not_a_real_feature") == []
