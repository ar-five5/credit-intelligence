from app.services.nl_summary import build_nl_summary

CONTRIBUTIONS = [
    {"feature": "utility_bill_timeliness", "value": 0.93, "contribution": -0.09},
    {"feature": "rent_payment_consistency", "value": 0.88, "contribution": -0.06},
    {"feature": "upi_txn_variance", "value": 0.22, "contribution": 0.05},
    {"feature": "device_app_tenure_months", "value": 3, "contribution": 0.12},
]


def test_summary_mentions_top_increasing_and_decreasing_features():
    text = build_nl_summary(0.35, "review", CONTRIBUTIONS)
    assert "device/app tenure" in text  # largest positive (risk-increasing) contribution
    assert "utility bill payment timeliness" in text  # largest negative (risk-reducing) contribution


def test_summary_is_deterministic():
    first = build_nl_summary(0.35, "review", CONTRIBUTIONS)
    second = build_nl_summary(0.35, "review", CONTRIBUTIONS)
    assert first == second


def test_summary_reflects_decision_and_score():
    text = build_nl_summary(0.12, "approve", CONTRIBUTIONS)
    assert "0.12" in text
    assert "approved" in text


def test_summary_handles_all_same_direction_contributions():
    only_negative = [c for c in CONTRIBUTIONS if c["contribution"] < 0]
    text = build_nl_summary(0.05, "approve", only_negative)
    assert "Factors reducing risk" in text
    assert "Factors increasing risk" not in text
