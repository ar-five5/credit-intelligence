"""SHAP-based explanations for the risk model — the ONLY source of explainability.
nl_summary.py renders these exact numbers as text; the frontend renders them as a waterfall
chart. Contributions are in risk-probability space: base_value + sum(contributions) == risk_score
(verified additive to ~1e-9). Never let an LLM generate or alter these numbers.
"""
from functools import lru_cache

import numpy as np
import shap

from app.ml.features import FEATURE_COLUMNS
from app.ml.model_registry import load_background, load_model


@lru_cache(maxsize=4)
def _get_explainer(version: str) -> shap.TreeExplainer:
    model = load_model(version)
    background = load_background(version)
    return shap.TreeExplainer(
        model, background, model_output="probability", feature_perturbation="interventional"
    )


#shap-explainer
def explain_prediction(version: str, feature_vector: np.ndarray) -> dict:
    """Risk-space SHAP: base_value + sum(contribution) == risk_score, exactly."""
    explainer = _get_explainer(version)
    shap_values_good = np.asarray(explainer.shap_values(feature_vector.reshape(1, -1))).reshape(-1)
    base_value_good = float(np.asarray(explainer.expected_value).reshape(-1)[0])

    # Flip "P(good)" space to "risk" space (risk_score = 1 - P(good)); additivity is preserved.
    base_value_risk = 1.0 - base_value_good
    contributions = [
        {
            "feature": name,
            "value": float(feature_vector[i]),
            "contribution": float(-shap_values_good[i]),
        }
        for i, name in enumerate(FEATURE_COLUMNS)
    ]
    contributions.sort(key=lambda c: abs(c["contribution"]), reverse=True)
    return {"base_value": base_value_risk, "contributions": contributions}
