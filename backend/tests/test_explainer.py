import pytest

from app.ml.explainer import explain_prediction
from app.ml.features import FEATURE_COLUMNS, build_feature_vector
from app.ml.model_registry import get_active_version, load_model

RAW = {
    "mobile_recharge_freq": 3.2,
    "mobile_recharge_regularity": 0.81,
    "utility_bill_timeliness": 0.93,
    "upi_txn_count": 47,
    "upi_txn_variance": 0.22,
    "rent_payment_consistency": 0.88,
    "device_app_tenure_months": 14,
}


def test_shap_contributions_sum_to_risk_score():
    version = get_active_version()
    model = load_model(version)
    vector = build_feature_vector(RAW)
    p_good = model.predict_proba(vector.reshape(1, -1))[0, 1]
    risk_score = 1.0 - p_good

    explanation = explain_prediction(version, vector)
    total = explanation["base_value"] + sum(c["contribution"] for c in explanation["contributions"])
    assert total == pytest.approx(risk_score, abs=1e-6)


def test_contributions_cover_every_feature_exactly_once():
    version = get_active_version()
    vector = build_feature_vector(RAW)
    explanation = explain_prediction(version, vector)
    names = [c["feature"] for c in explanation["contributions"]]
    assert sorted(names) == sorted(FEATURE_COLUMNS)
    assert len(names) == len(set(names))


def test_contributions_sorted_by_absolute_magnitude_desc():
    version = get_active_version()
    vector = build_feature_vector(RAW)
    explanation = explain_prediction(version, vector)
    magnitudes = [abs(c["contribution"]) for c in explanation["contributions"]]
    assert magnitudes == sorted(magnitudes, reverse=True)
