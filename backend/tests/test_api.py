from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_evaluate_endpoint_returns_auditable_trace() -> None:
    response = client.post(
        "/api/evaluate",
        json={
            "user_id": "employee-test",
            "resource": "engineering/build-dashboard",
            "identity_verified": True,
            "resource_authorized": True,
            "device_security_available": True,
            "device_trust_score": 0.96,
            "login_hour": 10,
            "failed_logins_24h": 0,
            "geo_distance_km": 4.0,
            "network_anomaly_score": 0.03,
            "resource_sensitivity": 0.4,
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["trace_id"].startswith("tc-")
    assert payload["evidence"]
    assert payload["model_info"]["algorithm"] == "IsolationForest"


def test_demo_endpoint_and_audit_store() -> None:
    response = client.post("/api/demo/missing_evidence")
    assert response.status_code == 200
    payload = response.json()
    assert payload["decision"] == "STEP_UP_VERIFICATION"
    audit_response = client.get("/api/audits?limit=5")
    assert audit_response.status_code == 200
    assert any(item["trace_id"] == payload["trace_id"] for item in audit_response.json())
