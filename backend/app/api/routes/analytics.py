from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.db_models import AgentExecutionLog, Feedback, Message, Profile
from app.schemas.api_schemas import FeedbackOut, FeedbackRequest
from app.services.analytics_service import get_analytics_summary, get_detailed_analytics

router = APIRouter()


@router.post("/feedback", response_model=FeedbackOut)
def submit_feedback(
    body: FeedbackRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    msg = (
        db.query(Message)
        .filter(Message.id == body.message_id, Message.user_id == user.id)
        .first()
    )
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")

    existing = (
        db.query(Feedback)
        .filter(Feedback.user_id == user.id, Feedback.message_id == body.message_id)
        .first()
    )
    if existing:
        existing.rating = body.rating
        existing.comment = body.comment
        db.commit()
        db.refresh(existing)
        return existing

    fb = Feedback(
        user_id=user.id,
        conversation_id=body.conversation_id,
        message_id=body.message_id,
        rating=body.rating,
        comment=body.comment,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return fb


@router.get("/summary")
def analytics_summary(
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_analytics_summary(db, user.id)


def _fetch_detailed(
    db: Session,
    user_id: str,
    days: Optional[int],
    start_date: Optional[date],
    end_date: Optional[date],
):
    try:
        return get_detailed_analytics(
            db, user_id, days=days, start_date=start_date, end_date=end_date
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/overview")
def analytics_overview(
    days: Optional[int] = Query(default=None, ge=1, le=3650),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _fetch_detailed(db, user.id, days, start_date, end_date)


@router.get("/conversations")
def analytics_conversations(
    days: Optional[int] = Query(default=None, ge=1, le=3650),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = _fetch_detailed(db, user.id, days, start_date, end_date)
    return {
        "total_conversations": data["kpis"]["total_conversations"],
        "total_messages": data["kpis"]["total_messages"],
        "avg_messages_per_conversation": data["kpis"]["avg_messages_per_conversation"],
        "daily_conversations": data["daily_conversations"],
    }


@router.get("/categories")
def analytics_categories(
    days: Optional[int] = Query(default=None, ge=1, le=3650),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"categories": _fetch_detailed(db, user.id, days, start_date, end_date)["categories"]}


@router.get("/sentiment")
def analytics_sentiment(
    days: Optional[int] = Query(default=None, ge=1, le=3650),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = _fetch_detailed(db, user.id, days, start_date, end_date)
    return {
        "label": "AI-inferred sentiment",
        "distribution": data["ai_sentiment"],
        "trend": data["sentiment_trend"],
    }


@router.get("/feedback")
def analytics_feedback(
    days: Optional[int] = Query(default=None, ge=1, le=3650),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = _fetch_detailed(db, user.id, days, start_date, end_date)
    return {
        "label": "Human-provided feedback",
        "total_feedback": data["kpis"]["total_feedback"],
        "satisfaction_percentage": data["kpis"]["satisfaction_percentage"],
        "feedback_response_rate": data["kpis"]["feedback_response_rate"],
        "distribution": data["human_feedback"],
    }


@router.get("/tokens")
def analytics_tokens(
    days: Optional[int] = Query(default=None, ge=1, le=3650),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = _fetch_detailed(db, user.id, days, start_date, end_date)
    return {
        "input_tokens": data["kpis"]["input_tokens"],
        "output_tokens": data["kpis"]["output_tokens"],
        "total_tokens": data["kpis"]["total_tokens"],
        "avg_tokens_per_request": data["kpis"]["avg_tokens_per_request"],
        "daily_tokens": data["daily_tokens"],
    }


@router.get("/costs")
def analytics_costs(
    days: Optional[int] = Query(default=None, ge=1, le=3650),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = _fetch_detailed(db, user.id, days, start_date, end_date)
    return {
        "estimated_cost_usd": data["kpis"]["estimated_cost_usd"],
        "avg_cost_per_conversation": data["kpis"]["avg_cost_per_conversation"],
        "model_breakdown": data["model_breakdown"],
        "daily_tokens": data["daily_tokens"],
    }


@router.get("/observability")
def analytics_observability(
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logs = (
        db.query(AgentExecutionLog)
        .filter(AgentExecutionLog.user_id == user.id)
        .order_by(AgentExecutionLog.created_at.desc())
        .limit(100)
        .all()
    )
    total = len(logs)
    successes = sum(1 for l in logs if l.success)
    avg_latency_ms = round(sum(l.duration_ms for l in logs) / total, 2) if total else 0.0
    return {
        "total_logged_stages": total,
        "success_rate_pct": round((successes / total) * 100, 2) if total else 0.0,
        "avg_stage_latency_ms": avg_latency_ms,
        "recent_stages": [
            {
                "execution_id": l.execution_id,
                "stage": l.agent_stage,
                "tool": l.tool_invocation,
                "duration_ms": l.duration_ms,
                "success": l.success,
                "tokens": l.token_count,
            }
            for l in logs[:20]
        ],
    }
