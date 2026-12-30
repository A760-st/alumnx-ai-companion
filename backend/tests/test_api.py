import io
from fastapi.testclient import TestClient
from docx import Document
from app.main import app

client = TestClient(app)


def _auth_headers(email: str) -> dict:
    res = client.post("/api/auth/token", json={"email": email, "full_name": email.split("@")[0]})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["database"] == "ok"


def test_knowledge_ingest_and_chat_rag():
    headers = _auth_headers("rag_tester@alumnx.ai")
    ingest_res = client.post(
        "/api/knowledge/ingest",
        headers=headers,
        json={
            "title": "Alumnx Programs",
            "source_name": "alumnx_kb_test.md",
            "content": "# AI FDE Program\nAlumnx AI Labs offers a Forward Deployed Engineer Fellowship.",
        },
    )
    assert ingest_res.status_code == 200
    assert ingest_res.json()["status"] in {"ingested", "skipped_duplicate"}

    chat_res = client.post(
        "/api/chat/send",
        headers=headers,
        json={"message": "What does Alumnx AI Labs offer?"},
    )
    assert chat_res.status_code == 200
    body = chat_res.json()
    assert body["conversation_id"]
    assert body["assistant_message"]["role"] == "assistant"
    assert body["token_usage"]["total_tokens"] >= 0


def test_user_isolation():
    h1 = _auth_headers("user1@alumnx.ai")
    h2 = _auth_headers("user2@alumnx.ai")

    c_res = client.post("/api/chat/conversations", headers=h1, json={"title": "Private Chat"})
    assert c_res.status_code == 200
    conv_id = c_res.json()["id"]

    # User 2 must not be able to read User 1's conversation
    m_res = client.get(f"/api/chat/conversations/{conv_id}/messages", headers=h2)
    assert m_res.status_code == 404


def test_feedback_and_analytics():
    headers = _auth_headers("analytics@alumnx.ai")
    chat_res = client.post(
        "/api/chat/send",
        headers=headers,
        json={"message": "This is great, thanks!"},
    )
    assert chat_res.status_code == 200
    conv_id = chat_res.json()["conversation_id"]
    msg_id = chat_res.json()["assistant_message"]["id"]

    fb_res = client.post(
        "/api/analytics/feedback",
        headers=headers,
        json={"conversation_id": conv_id, "message_id": msg_id, "rating": "happy"},
    )
    assert fb_res.status_code == 200
    assert fb_res.json()["rating"] == "happy"

    summary_res = client.get("/api/analytics/summary", headers=headers)
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert summary["total_conversations"] >= 1
    assert summary["total_messages"] >= 2
    assert len(summary["human_feedback_distribution"]) >= 1
    assert len(summary["ai_sentiment_distribution"]) >= 1


def test_resume_upload_docx():
    headers = _auth_headers("resume@alumnx.ai")
    doc = Document()
    doc.add_paragraph("Jane Doe")
    doc.add_paragraph("Skills: Python, FastAPI, TypeScript, Next.js, SQL")
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)

    res = client.post(
        "/api/resumes/upload",
        headers=headers,
        files={"file": ("jane_resume.docx", buf, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["filename"] == "jane_resume.docx"
    assert "Python" in data["candidate_profile"]["programming_languages"]
    assert data["mcp_status"] in {"unconfigured", "ok", "error"}
