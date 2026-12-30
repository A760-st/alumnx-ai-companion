import time
import uuid
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.models.db_models import Conversation, Message
from app.services.gemini_service import GeminiService
from app.services.knowledge_service import retrieve_relevant_chunks
from app.services.token_service import log_agent_execution, record_token_usage

GROUNDING_SYSTEM_PROMPT = """You are the official Alumnx AI Labs Forward Deployed Engineer (FDE) Assistant.
Your primary responsibility is to answer user questions accurately using ONLY the provided Alumnx Knowledge Base context and conversation history.

STRICT GROUNDING RULES:
1. Treat the retrieved Knowledge Base chunks as the primary source of truth.
2. NEVER fabricate or invent organizational information, founders, programs, cohorts, dates, fees, success stories, or job listings.
3. If the requested information is not present in the retrieved Knowledge Base context, explicitly state:
   "I could not find that information in the official Alumnx Knowledge Base."
4. Cite the relevant Knowledge Base section/source when answering.
5. Keep answers clear, structured, helpful, and concise.
"""


def _classify_question(query: str) -> str:
    q = query.lower()
    if any(k in q for k in ["resume", "cv", "job", "role", "hiring", "career", "match"]):
        return "jobs_and_resume"
    if any(k in q for k in ["cohort", "program", "course", "curriculum", "fee", "duration"]):
        return "programs_and_cohorts"
    if any(k in q for k in ["founder", "alumnx", "about", "mission", "story", "success"]):
        return "organization"
    return "general"


def handle_chat_turn(
    db: Session,
    *,
    user_id: str,
    user_text: str,
    conversation_id: Optional[str] = None,
) -> Dict[str, Any]:
    execution_id = str(uuid.uuid4())
    settings = get_settings()

    # 1. Resolve or create conversation (with strict user isolation)
    if conversation_id:
        conv = (
            db.query(Conversation)
            .filter(Conversation.id == conversation_id, Conversation.user_id == user_id)
            .first()
        )
        if not conv:
            raise ValueError("Conversation not found or access denied")
    else:
        conv = Conversation(
            user_id=user_id,
            title=user_text[:60] + ("..." if len(user_text) > 60 else ""),
            category=_classify_question(user_text),
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

    # 2. Persist user message
    user_msg = Message(
        conversation_id=conv.id,
        user_id=user_id,
        role="user",
        content=user_text,
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    # 3. Retrieve conversation history (last 8 messages for context)
    history = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id, Message.id != user_msg.id)
        .order_by(Message.created_at.desc())
        .limit(8)
        .all()
    )
    history_lines = [f"{m.role.upper()}: {m.content}" for m in reversed(history)]
    history_block = "\n".join(history_lines) if history_lines else "No prior messages."

    # 4. Semantic / RAG retrieval
    t0 = time.perf_counter()
    chunks = retrieve_relevant_chunks(db, user_text, top_k=5)
    rag_ms = int((time.perf_counter() - t0) * 1000)
    log_agent_execution(
        db,
        execution_id=execution_id,
        user_id=user_id,
        conversation_id=conv.id,
        agent_stage="knowledge_retrieval",
        tool_invocation="retrieve_relevant_chunks",
        duration_ms=rag_ms,
        success=True,
    )

    if chunks:
        context_block = "\n\n".join(
            f"[Source: {c['title']} | Section: {c['section']} | Score: {c['score']}]\n{c['content']}"
            for c in chunks
        )
    else:
        context_block = "NO_KNOWLEDGE_BASE_CHUNKS_FOUND"

    prompt = (
        f"CONVERSATION HISTORY:\n{history_block}\n\n"
        f"RETRIEVED KNOWLEDGE BASE CONTEXT:\n{context_block}\n\n"
        f"USER QUESTION:\n{user_text}"
    )

    # 5. Gemini Inference
    gemini = GeminiService()
    try:
        answer_text, in_tok, out_tok, is_est, gen_ms = gemini.generate_text(
            prompt=prompt,
            system_instruction=GROUNDING_SYSTEM_PROMPT,
            temperature=0.2,
        )
        log_agent_execution(
            db,
            execution_id=execution_id,
            user_id=user_id,
            conversation_id=conv.id,
            agent_stage="gemini_inference",
            tool_invocation=settings.gemini_chat_model,
            duration_ms=gen_ms,
            success=True,
            token_count=in_tok + out_tok,
        )
    except Exception as exc:
        log_agent_execution(
            db,
            execution_id=execution_id,
            user_id=user_id,
            conversation_id=conv.id,
            agent_stage="gemini_inference",
            tool_invocation=settings.gemini_chat_model,
            duration_ms=0,
            success=False,
            error_message=str(exc)[:300],
        )
        answer_text = "I encountered an error while generating a response. Please try again."
        in_tok, out_tok, is_est, gen_ms = 0, 0, True, 0

    sources = [
        {"title": c["title"], "section": c["section"], "score": c["score"]}
        for c in chunks
    ]

    # 6. Persist assistant message
    assistant_msg = Message(
        conversation_id=conv.id,
        user_id=user_id,
        role="assistant",
        content=answer_text,
        sources=sources,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    # 7. Record token usage
    token_rec = record_token_usage(
        db,
        user_id=user_id,
        conversation_id=conv.id,
        message_id=assistant_msg.id,
        model_name=settings.gemini_chat_model,
        stage="conversation_rag",
        input_tokens=in_tok,
        output_tokens=out_tok,
        is_estimated=is_est,
        duration_ms=gen_ms,
    )

    return {
        "conversation_id": conv.id,
        "user_message": user_msg,
        "assistant_message": assistant_msg,
        "sources": sources,
        "token_usage": {
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "total_tokens": in_tok + out_tok,
            "is_estimated": is_est,
            "estimated_cost_usd": float(token_rec.estimated_cost_usd),
            "model_name": settings.gemini_chat_model,
            "duration_ms": gen_ms,
        },
        "execution_id": execution_id,
    }
