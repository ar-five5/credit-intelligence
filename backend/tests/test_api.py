import app.routers.assistant as assistant_module
from app.models import Applicant, PolicyDoc
from tests.conftest import auth_headers

MANUAL_FEATURES = {
    "mobile_recharge_freq": 3.2,
    "mobile_recharge_regularity": 0.81,
    "utility_bill_timeliness": 0.93,
    "upi_txn_count": 47,
    "upi_txn_variance": 0.22,
    "rent_payment_consistency": 0.88,
    "device_app_tenure_months": 14,
}


def test_login_success(client):
    resp = client.post("/auth/login", json={"username": "officer1", "password": "Officer@123"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["role"] == "officer"
    assert body["access_token"]


def test_login_wrong_password_rejected(client):
    resp = client.post("/auth/login", json={"username": "officer1", "password": "wrong"})
    assert resp.status_code == 401


def test_score_requires_auth(client):
    resp = client.post("/score", json={"features": MANUAL_FEATURES})
    assert resp.status_code in (401, 403)


def test_score_with_manual_features_writes_audit_record(client):
    headers = auth_headers(client, "officer")
    resp = client.post("/score", json={"features": MANUAL_FEATURES, "region": "north"}, headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["decision"] in ("approve", "review", "decline")
    assert body["audit_id"] is not None
    total = body["base_value"] + sum(c["contribution"] for c in body["contributions"])
    assert abs(total - body["risk_score"]) < 1e-6


def test_score_with_manual_features_missing_region_rejected(client):
    """Without a region, protected_group would fall back to "unknown" and leak a spurious fifth
    group into the live disparate-impact calculation — region is required for manual entry."""
    headers = auth_headers(client, "officer")
    resp = client.post("/score", json={"features": MANUAL_FEATURES}, headers=headers)
    assert resp.status_code == 422


def test_score_with_applicant_id_uses_stored_features(client, db_session):
    db_session.add(Applicant(
        applicant_id="SYN-TEST-1", region="south", true_label=1, is_synthetic=True, **MANUAL_FEATURES,
    ))
    db_session.commit()

    headers = auth_headers(client, "officer")
    resp = client.post("/score", json={"applicant_id": "SYN-TEST-1"}, headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["applicant_id"] == "SYN-TEST-1"


def test_score_unknown_applicant_id_returns_404(client):
    headers = auth_headers(client, "officer")
    resp = client.post("/score", json={"applicant_id": "SYN-DOES-NOT-EXIST"}, headers=headers)
    assert resp.status_code == 404


def test_audit_list_and_detail_roundtrip(client):
    headers = auth_headers(client, "officer")
    score_resp = client.post("/score", json={"features": MANUAL_FEATURES, "region": "east"}, headers=headers)
    audit_id = score_resp.json()["audit_id"]

    list_resp = client.get("/audit", headers=headers)
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] >= 1

    detail_resp = client.get(f"/audit/{audit_id}", headers=headers)
    assert detail_resp.status_code == 200
    assert detail_resp.json()["id"] == audit_id
    assert detail_resp.json()["feature_values"] == MANUAL_FEATURES


def test_audit_detail_unknown_id_returns_404(client):
    headers = auth_headers(client, "officer")
    resp = client.get("/audit/999999", headers=headers)
    assert resp.status_code == 404


def test_verify_chain_endpoint_valid_after_scoring(client):
    headers = auth_headers(client, "officer")
    for _ in range(3):
        client.post("/score", json={"features": MANUAL_FEATURES, "region": "west"}, headers=headers)

    resp = client.get("/audit/verify-chain", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["valid"] is True
    assert body["records_checked"] >= 3


def test_reexplain_reproduces_stored_decision(client):
    headers = auth_headers(client, "officer")
    score_resp = client.post("/score", json={"features": MANUAL_FEATURES, "region": "south"}, headers=headers)
    audit_id = score_resp.json()["audit_id"]

    resp = client.post(f"/audit/{audit_id}/re-explain", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["matches_stored_record"] is True
    assert abs(body["recomputed_risk_score"] - score_resp.json()["risk_score"]) < 1e-6


def test_compliance_endpoints_forbidden_for_officer(client):
    headers = auth_headers(client, "officer")
    resp = client.get("/compliance/approval-by-group", headers=headers)
    assert resp.status_code == 403


def test_compliance_endpoints_allowed_for_compliance_role(client):
    headers = auth_headers(client, "compliance")
    client.post("/score", json={"features": MANUAL_FEATURES, "region": "north"},
                headers=auth_headers(client, "officer"))

    resp = client.get("/compliance/approval-by-group", headers=headers)
    assert resp.status_code == 200

    resp = client.get("/compliance/accuracy-by-group", headers=headers)
    assert resp.status_code == 200

    resp = client.get("/compliance/regional-metrics", headers=headers)
    assert resp.status_code == 200
    regional = resp.json()
    assert set(regional) == {
        "approval_rate_by_group", "accuracy_by_group", "default_recall_by_group",
        "false_rejection_rate_by_group",
    }
    assert regional["default_recall_by_group"]
    assert regional["false_rejection_rate_by_group"]

    resp = client.get("/compliance/bias-mitigation-comparison", headers=headers)
    assert resp.status_code == 200
    assert "v1" in resp.json() and "v1-mitigated" in resp.json()

    resp = client.get("/compliance/drift", headers=headers)
    assert resp.status_code == 200


def test_assistant_query_requires_auth(client):
    resp = client.post("/assistant/query", json={"question": "How long are records kept?"})
    assert resp.status_code in (401, 403)


def test_assistant_query_returns_grounded_answer_with_sources(client, db_session, monkeypatch):
    db_session.add(PolicyDoc(
        title="Audit Record Retention", chunk_text="Records kept 7 years.", embedding=[1.0, 0.0, 0.0],
    ))
    db_session.commit()

    monkeypatch.setattr(assistant_module, "embed_text", lambda question: [1.0, 0.0, 0.0])
    monkeypatch.setattr(
        assistant_module, "generate_grounded_answer",
        lambda question, chunks: f"Answer grounded in {len(chunks)} doc(s).",
    )

    headers = auth_headers(client, "officer")
    resp = client.post("/assistant/query", json={"question": "How long are records kept?"}, headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["answer"] == "Answer grounded in 1 doc(s)."
    assert body["sources"][0]["title"] == "Audit Record Retention"


def test_assistant_query_no_matching_docs_returns_guardrail_message(client, monkeypatch):
    monkeypatch.setattr(assistant_module, "embed_text", lambda question: [1.0, 0.0, 0.0])
    headers = auth_headers(client, "officer")
    resp = client.post("/assistant/query", json={"question": "How long are records kept?"}, headers=headers)
    assert resp.status_code == 200
    assert "No relevant policy document" in resp.json()["answer"]
    assert resp.json()["sources"] == []


def test_assistant_query_claude_api_error_returns_clean_502(client, db_session, monkeypatch):
    """A Claude API failure (bad key, rate limit, network) must surface as a clean JSON error,
    never as a raw unhandled 500 — found via manual integration testing against a real (but
    invalid) API key."""
    import anthropic
    import httpx

    db_session.add(PolicyDoc(title="Doc", chunk_text="text", embedding=[1.0, 0.0, 0.0]))
    db_session.commit()

    def _raise(question, chunks):
        raise anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com/v1/messages"))

    monkeypatch.setattr(assistant_module, "embed_text", lambda question: [1.0, 0.0, 0.0])
    monkeypatch.setattr(assistant_module, "generate_grounded_answer", _raise)

    headers = auth_headers(client, "officer")
    resp = client.post("/assistant/query", json={"question": "test"}, headers=headers)
    assert resp.status_code == 502
    assert resp.headers["content-type"].startswith("application/json")
    assert "detail" in resp.json()


def test_assistant_query_embedding_failure_returns_clean_502(client, monkeypatch):
    def _raise(question):
        raise RuntimeError("network unreachable")

    monkeypatch.setattr(assistant_module, "embed_text", _raise)
    headers = auth_headers(client, "officer")
    resp = client.post("/assistant/query", json={"question": "test"}, headers=headers)
    assert resp.status_code == 502
    assert resp.headers["content-type"].startswith("application/json")


def test_list_applicants(client, db_session):
    db_session.add(Applicant(applicant_id="SYN-A1", region="north", true_label=1, is_synthetic=True, **MANUAL_FEATURES))
    db_session.add(Applicant(applicant_id="SYN-A2", region="south", true_label=0, is_synthetic=True, **MANUAL_FEATURES))
    db_session.commit()

    headers = auth_headers(client, "officer")
    resp = client.get("/applicants", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["total"] == 2

    resp = client.get("/applicants?region=north", headers=headers)
    assert resp.json()["total"] == 1
    assert resp.json()["applicants"][0]["applicant_id"] == "SYN-A1"


def test_get_applicant_detail_and_404(client, db_session):
    db_session.add(Applicant(applicant_id="SYN-A1", region="north", true_label=1, is_synthetic=True, **MANUAL_FEATURES))
    db_session.commit()

    headers = auth_headers(client, "officer")
    resp = client.get("/applicants/SYN-A1", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["region"] == "north"

    resp = client.get("/applicants/SYN-NOPE", headers=headers)
    assert resp.status_code == 404


def test_model_versions_forbidden_for_officer(client):
    headers = auth_headers(client, "officer")
    resp = client.get("/model/versions", headers=headers)
    assert resp.status_code == 403


def test_model_versions_allowed_for_admin(client):
    headers = auth_headers(client, "admin")
    resp = client.get("/model/versions", headers=headers)
    assert resp.status_code == 200
    versions = {v["version"] for v in resp.json()}
    assert "v1" in versions
