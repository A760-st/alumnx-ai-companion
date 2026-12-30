from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from app.services.conversation_service import handle_chat_turn


def classify_intent(message: str) -> str:
    """
    Deterministic intent classifier for routing user requests:
    - alumnx_rag: Alumnx AI Labs, founders, programs, cohorts, mentorship, talent hunt
    - job_search: finding jobs, openings, roles
    - resume_analysis: resume review, CV feedback
    - job_gap_analysis: skill gap, suitability
    - career_roadmap: learning roadmap, upskilling plan
    - general_chat: greetings or general conversation
    """
    q = message.lower()
    if any(k in q for k in ["roadmap", "learning plan", "upskill", "what should i learn"]):
        return "career_roadmap"
    if any(k in q for k in ["skill gap", "missing skill", "suitability", "am i eligible"]):
        return "job_gap_analysis"
    if any(k in q for k in ["find job", "search job", "job opening", "hiring", "open roles", "jobs for"]):
        return "job_search"
    if any(k in q for k in ["resume", "cv", "bullet point"]):
        return "resume_analysis"
    if any(
        k in q
        for k in [
            "alumnx",
            "founder",
            "accelerator",
            "mentorship",
            "talent hunt",
            "cohort",
            "program",
            "course",
            "fee",
            "eligibility",
        ]
    ):
        return "alumnx_rag"
    return "general_chat"


def orchestrate_message(
    db: Session,
    *,
    user_id: str,
    user_text: str,
    conversation_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Central AI orchestration layer that routes requests to the appropriate service
    and records which service handled the request.
    """
    intent = classify_intent(user_text)
    result = handle_chat_turn(
        db,
        user_id=user_id,
        user_text=user_text,
        conversation_id=conversation_id,
    )
    result["intent"] = intent
    result["handled_by"] = "knowledge_rag" if intent == "alumnx_rag" else intent
    return result
