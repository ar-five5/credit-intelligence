"""Builds a natural-language explanation strictly from SHAP contribution numbers — a
deterministic template, never an LLM call. This guarantees the text can never disagree with
the SHAP waterfall chart, since both render the same underlying vector.
"""

FEATURE_LABELS = {
    "mobile_recharge_freq": "mobile recharge frequency",
    "mobile_recharge_regularity": "mobile recharge regularity",
    "utility_bill_timeliness": "utility bill payment timeliness",
    "upi_txn_count": "UPI transaction count",
    "upi_txn_variance": "UPI transaction variance",
    "rent_payment_consistency": "rent payment consistency",
    "device_app_tenure_months": "device/app tenure",
}

DECISION_TEXT = {
    "approve": "approved",
    "review": "flagged for manual review",
    "decline": "declined",
}


def _describe(contribution: dict) -> str:
    label = FEATURE_LABELS.get(contribution["feature"], contribution["feature"])
    return f"{label} ({contribution['value']:.2f})"


#shap-explainer
def build_nl_summary(risk_score: float, decision: str, contributions: list[dict]) -> str:
    increasing = sorted(
        (c for c in contributions if c["contribution"] > 0),
        key=lambda c: c["contribution"], reverse=True,
    )
    decreasing = sorted(
        (c for c in contributions if c["contribution"] < 0),
        key=lambda c: c["contribution"],
    )

    parts = [f"Risk score {risk_score:.2f} - application {DECISION_TEXT.get(decision, decision)}."]
    if increasing:
        parts.append(f"Factors increasing risk: {', '.join(_describe(c) for c in increasing[:2])}.")
    if decreasing:
        parts.append(f"Factors reducing risk: {', '.join(_describe(c) for c in decreasing[:2])}.")
    return " ".join(parts)
