from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _auth_headers(email: str) -> dict:
    res = client.post("/api/auth/token", json={"email": email, "full_name": email.split("@")[0]})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_application_tracker_and_isolation():
    h1 = _auth_headers("career_u1@alumnx.ai")
    h2 = _auth_headers("career_u2@alumnx.ai")

    c = client.post(
        "/api/career/applications",
        headers=h1,
        json={"job_title": "AI Engineer", "company": "Alumnx Labs", "stage": "Interested"},
    )
    assert c.status_code == 200
    app_id = c.json()["id"]

    u = client.patch(f"/api/career/applications/{app_id}", headers=h1, json={"stage": "Applied"})
    assert u.status_code == 200
    assert u.json()["stage"] == "Applied"

    # User 2 cannot update User 1's application
    forbidden = client.patch(f"/api/career/applications/{app_id}", headers=h2, json={"stage": "Offer"})
    assert forbidden.status_code == 404

    d = client.delete(f"/api/career/applications/{app_id}", headers=h1)
    assert d.status_code == 200


def test_interview_coach_calendar_portfolio_and_search():
    headers = _auth_headers("career_full@alumnx.ai")

    q = client.post("/api/career/interview/question", headers=headers, json={"role": "Backend Engineer", "category": "technical"})
    assert q.status_code == 200
    sid = q.json()["id"]

    ev = client.post("/api/career/interview/evaluate", headers=headers, json={"session_id": sid, "user_answer": "I use FastAPI with Pydantic validation and async SQLAlchemy."})
    assert ev.status_code == 200
    assert ev.json()["ai_feedback"]

    cal = client.post("/api/career/calendar", headers=headers, json={"title": "Tech Screen", "event_date": "2026-12-31"})
    assert cal.status_code == 200

    port = client.post("/api/career/portfolio", headers=headers, json={"title": "Alumnx RAG", "description": "Built RAG with pgvector", "technologies": ["Python", "FastAPI"]})
    assert port.status_code == 200

    srch = client.get("/api/career/search?q=Alumnx", headers=headers)
    assert srch.status_code == 200
    assert len(srch.json()["portfolio"]) >= 1

    rd = client.get("/api/career/readiness", headers=headers)
    assert rd.status_code == 200
    assert "dimensions" in rd.json()

    ins = client.get("/api/career/applications/insights", headers=headers)
    assert ins.status_code == 200
    assert "total_applications" in ins.json()

    pdf = client.get("/api/career/report/pdf", headers=headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF-")
