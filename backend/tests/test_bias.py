from app.models import User
from app.services.audit_logger import append_audit_record
from app.services.bias import (
    accuracy_by_group, approval_rate_by_group, disparate_impact_ratio, mitigation_comparison,
)


def _make_user(db_session) -> User:
    user = User(username="officer1", password_hash="x", role="officer")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def _seed_record(db_session, user_id, region, decision):
    append_audit_record(
        db_session, applicant_id=f"SYN-{region}-{decision}", actor_user_id=user_id, model_version="v1",
        feature_values={"mobile_recharge_freq": 3.0}, risk_score=0.3 if decision == "approve" else 0.7,
        decision=decision, base_value=0.4,
        shap_contributions=[{"feature": "mobile_recharge_freq", "value": 3.0, "contribution": -0.1}],
        nl_summary="test", protected_group=region,
    )


def test_approval_rate_by_group_computes_from_audit_log(db_session):
    user = _make_user(db_session)
    _seed_record(db_session, user.id, "north", "approve")
    _seed_record(db_session, user.id, "north", "approve")
    _seed_record(db_session, user.id, "south", "decline")
    _seed_record(db_session, user.id, "south", "approve")

    rates = approval_rate_by_group(db_session)
    assert rates["north"] == 1.0
    assert rates["south"] == 0.5


def test_approval_rate_by_group_empty_when_no_records(db_session):
    assert approval_rate_by_group(db_session) == {}


def test_disparate_impact_ratio_flags_below_four_fifths():
    result = disparate_impact_ratio({"north": 0.8, "south": 0.5})
    assert result["ratio"] == 0.625
    assert result["passes_four_fifths_rule"] is False


def test_disparate_impact_ratio_passes_when_close():
    result = disparate_impact_ratio({"north": 0.8, "south": 0.7})
    assert result["passes_four_fifths_rule"] is True


def test_disparate_impact_ratio_needs_at_least_two_groups():
    result = disparate_impact_ratio({"north": 0.8})
    assert result["ratio"] is None
    assert result["passes_four_fifths_rule"] is None


def test_accuracy_by_group_reads_from_active_model_metadata():
    result = accuracy_by_group()
    assert set(result.keys()) == {"east", "north", "south", "west"}
    assert all(0.0 <= v <= 1.0 for v in result.values())


def test_mitigation_comparison_shows_improved_disparate_impact():
    comparison = mitigation_comparison()
    assert "v1" in comparison and "v1-mitigated" in comparison
    baseline_ratio = comparison["v1"]["disparate_impact"]["ratio"]
    mitigated_ratio = comparison["v1-mitigated"]["disparate_impact"]["ratio"]
    assert mitigated_ratio > baseline_ratio
    assert "utility_bill_timeliness" not in comparison["v1-mitigated"]["features_used"]
