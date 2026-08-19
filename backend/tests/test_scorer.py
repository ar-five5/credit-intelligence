import pytest

from app.ml.model_registry import get_active_version
from app.ml.scorer import score_applicant

RAW = {
    "mobile_recharge_freq": 3.2,
    "mobile_recharge_regularity": 0.81,
    "utility_bill_timeliness": 0.93,
    "upi_txn_count": 47,
    "upi_txn_variance": 0.22,
    "rent_payment_consistency": 0.88,
    "device_app_tenure_months": 14,
}


def test_score_applicant_stamps_active_model_version():
    result = score_applicant(RAW)
    assert result["model_version"] == get_active_version()


def test_score_applicant_risk_score_in_unit_interval():
    result = score_applicant(RAW)
    assert 0.0 <= result["risk_score"] <= 1.0


@pytest.mark.parametrize(
    "risk_score,expected_decision",
    [(0.10, "approve"), (0.50, "review"), (0.90, "decline")],
)
def test_decision_thresholds(risk_score, expected_decision, monkeypatch):
    from app.ml import scorer as scorer_module

    monkeypatch.setattr(scorer_module, "load_model", lambda version: _FixedProbaModel(1 - risk_score))
    monkeypatch.setattr(scorer_module, "explain_prediction", lambda version, vector: {
        "base_value": 0.0, "contributions": [],
    })
    result = scorer_module.score_applicant(RAW)
    assert result["decision"] == expected_decision


def test_score_is_deterministic_for_same_input():
    first = score_applicant(RAW)
    second = score_applicant(RAW)
    assert first["risk_score"] == second["risk_score"]
    assert first["decision"] == second["decision"]


class _FixedProbaModel:
    """Stub model returning a fixed P(good) so decision-threshold logic can be tested in isolation."""

    def __init__(self, p_good: float):
        self._p_good = p_good

    def predict_proba(self, X):
        import numpy as np
        return np.array([[1 - self._p_good, self._p_good]])
