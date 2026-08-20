"""Runs the versioned model on validated alt-data features and attaches a SHAP explanation.
This module — not an LLM — is the sole source of the risk score and its explanation.
"""
from app.config import get_settings
from app.ml.explainer import explain_prediction
from app.ml.features import build_feature_vector
from app.ml.model_registry import get_active_version, load_model

_settings = get_settings()
APPROVE_MAX = _settings.approve_max_threshold
REVIEW_MAX = _settings.review_max_threshold


def _decide(risk_score: float) -> str:
    if risk_score < APPROVE_MAX:
        return "approve"
    if risk_score < REVIEW_MAX:
        return "review"
    return "decline"


#creditworthiness-eval
def score_applicant(raw_features: dict) -> dict:
    version = get_active_version()
    model = load_model(version)
    feature_vector = build_feature_vector(raw_features)

    p_good = float(model.predict_proba(feature_vector.reshape(1, -1))[0, 1])
    risk_score = 1.0 - p_good

    explanation = explain_prediction(version, feature_vector)

    return {
        "model_version": version,
        "risk_score": risk_score,
        "decision": _decide(risk_score),
        "base_value": explanation["base_value"],
        "contributions": explanation["contributions"],
    }
