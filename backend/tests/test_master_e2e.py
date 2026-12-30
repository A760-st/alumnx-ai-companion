import io
from fastapi.testclient import TestClient
from docx import Document
from app.main import app
from app.services.orchestrator_service import classify_intent

client = TestClient(app)


def _auth_headers(email: str) -> dict:
    res = client.post("/api/auth/token", json={"email": email, "full_name": email.split("@")[0]})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_orchestrator_intent_routing():
    assert classify_intent("What is the AI FDE Accelerator?") == "alumnx_rag"
    assert classify_intent("Find jobs for Python backend") == "job_search"
    assert classify_intent("Review my resume") == "resume_analysis"
    assert classify_intent("What is my skill gap?") == "job_gap_analysis"
    assert classify_intent("Give me a learning roadmap") == "career_roadmap"
    assert classify_intent("Hello there") == "general_chat"


def test_resume_edit_delete_and_isolation():
    h1 = _auth_headers("master_u1@alumnx.ai")
    h2 = _auth_headers("master_u2@alumnx.ai")

    doc = Document()
    doc.add_paragraph("Alex Rivera")
    doc.add_paragraph("Skills: Python, FastAPI, SQL")
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)

    up = client.post(
        "/api/resumes/upload",
        headers=h1,
        files={"file": ("alex.docx", buf, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert up.status_code == 200
    resume_id = up.json()["resume_id"]

    # Edit profile
    ed = client.put(
        f"/api/resumes/{resume_id}/profile",
        headers=h1,
        json={"skills": ["Python", "FastAPI", "SQL", "Docker"]},
    )
    assert ed.status_code == 200
    assert "Docker" in ed.json()["skills"]

    # User 2 cannot delete User 1's resume
    del_forbidden = client.delete(f"/api/resumes/{resume_id}", headers=h2)
    assert del_forbidden.status_code == 404

    # User 1 can delete their own resume
    del_ok = client.delete(f"/api/resumes/{resume_id}", headers=h1)
    assert del_ok.status_code == 200
    assert del_ok.json()["deleted"] is True


def test_career_roadmap_and_observability():
    headers = _auth_headers("master_obs@alumnx.ai")
    rm = client.post(
        "/api/resumes/career-roadmap",
        headers=headers,
        json={"job_title": "AI Engineer", "missing_skills": ["Kubernetes", "pgvector"]},
    )
    assert rm.status_code == 200
    assert len(rm.json()["roadmap"]) == 2

    obs = client.get("/api/analytics/observability", headers=headers)
    assert obs.status_code == 200
    assert "total_logged_stages" in obs.json()
