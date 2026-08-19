from app.models import Applicant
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


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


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
