from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _auth_headers(email: str) -> dict:
    res = client.post("/api/auth/token", json={"email": email, "full_name": email.split("@")[0]})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_analytics_empty_user_and_isolation():
    headers = _auth_headers("empty_phase4@alumnx.ai")
    res = client.get("/api/analytics/overview", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["kpis"]["total_conversations"] == 0
    assert data["kpis"]["satisfaction_percentage"] == 0.0
    assert data["kpis"]["total_tokens"] == 0


def test_analytics_invalid_date_range():
    headers = _auth_headers("date_phase4@alumnx.ai")
    res = client.get(
        "/api/analytics/overview?start_date=2026-12-30&end_date=2026-12-01",
        headers=headers,
    )
    assert res.status_code == 400


def test_analytics_all_endpoints_and_date_filter():
    headers = _auth_headers("full_phase4@alumnx.ai")
    for path in [
        "/api/analytics/overview?days=30",
        "/api/analytics/conversations?days=7",
        "/api/analytics/categories",
        "/api/analytics/sentiment",
        "/api/analytics/feedback",
        "/api/analytics/tokens",
        "/api/analytics/costs",
    ]:
        res = client.get(path, headers=headers)
        assert res.status_code == 200, f"Failed on {path}: {res.text}"

    sent = client.get("/api/analytics/sentiment", headers=headers).json()
    assert sent["label"] == "AI-inferred sentiment"

    fb = client.get("/api/analytics/feedback", headers=headers).json()
    assert fb["label"] == "Human-provided feedback"
