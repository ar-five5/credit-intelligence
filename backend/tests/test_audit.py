from app.models import User
from app.services.audit_logger import GENESIS_HASH, append_audit_record, verify_chain

SAMPLE = dict(
    applicant_id="SYN-00001",
    model_version="v1",
    feature_values={"mobile_recharge_freq": 3.2},
    risk_score=0.27,
    decision="approve",
    base_value=0.41,
    shap_contributions=[{"feature": "mobile_recharge_freq", "value": 3.2, "contribution": -0.05}],
    nl_summary="Risk score 0.27 - application approved.",
    protected_group="north",
)


def _make_user(db_session) -> User:
    user = User(username="officer1", password_hash="x", role="officer")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_first_record_chains_to_genesis(db_session):
    user = _make_user(db_session)
    record = append_audit_record(db_session, actor_user_id=user.id, **SAMPLE)
    assert record.prev_hash == GENESIS_HASH
    assert len(record.record_hash) == 64


def test_second_record_chains_to_first(db_session):
    user = _make_user(db_session)
    first = append_audit_record(db_session, actor_user_id=user.id, **SAMPLE)
    second = append_audit_record(db_session, actor_user_id=user.id, **{**SAMPLE, "applicant_id": "SYN-00002"})
    assert second.prev_hash == first.record_hash
    assert second.record_hash != first.record_hash


def test_verify_chain_passes_on_untampered_records(db_session):
    user = _make_user(db_session)
    for i in range(5):
        append_audit_record(db_session, actor_user_id=user.id, **{**SAMPLE, "applicant_id": f"SYN-{i:05d}"})
    result = verify_chain(db_session)
    assert result["valid"] is True
    assert result["broken_at_id"] is None


def test_verify_chain_detects_tampering(db_session):
    user = _make_user(db_session)
    append_audit_record(db_session, actor_user_id=user.id, **SAMPLE)
    tampered = append_audit_record(db_session, actor_user_id=user.id, **{**SAMPLE, "applicant_id": "SYN-00002"})
    append_audit_record(db_session, actor_user_id=user.id, **{**SAMPLE, "applicant_id": "SYN-00003"})

    # Simulate an out-of-band tamper: directly rewrite a stored field without going through
    # append_audit_record (which is the only sanctioned write path).
    tampered.risk_score = 0.01
    tampered.decision = "approve"
    db_session.commit()

    result = verify_chain(db_session)
    assert result["valid"] is False
    assert result["broken_at_id"] == tampered.id


def test_audit_logger_exposes_no_update_or_delete_function():
    import app.services.audit_logger as audit_logger_module

    public_names = [n for n in dir(audit_logger_module) if not n.startswith("_")]
    assert not any("update" in n.lower() or "delete" in n.lower() for n in public_names)
