from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.db_models import (
    Conversation,
    Feedback,
    Message,
    SentimentEvaluation,
    TokenUsage,
)
from app.services.gemini_service import GeminiService


def resolve_date_range(
    days: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> Tuple[Optional[datetime], Optional[datetime]]:
    if start_date and end_date and start_date > end_date:
        raise ValueError("start_date cannot be after end_date")
    if start_date or end_date:
        start_dt = (
            datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc)
            if start_date
            else None
        )
        end_dt = (
            datetime.combine(end_date, datetime.max.time(), tzinfo=timezone.utc)
            if end_date
            else None
        )
        return start_dt, end_dt
    if days is not None and days > 0:
        now = datetime.now(timezone.utc)
        return now - timedelta(days=days), now
    return None, None


def evaluate_and_store_sentiment(
    db: Session,
    *,
    user_id: str,
    conversation_id: str,
    message_id: str,
    text: str,
) -> SentimentEvaluation:
    """
    Independently evaluates AI sentiment (positive | neutral | negative)
    and stores it separately from explicit human feedback.
    """
    sentiment = "neutral"
    confidence = 0.7
    rationale = "Rule-based baseline sentiment."

    if not text or not text.strip():
        rationale = "Empty or whitespace message."
    else:
        gemini = GeminiService()
        if gemini.is_configured:
            try:
                prompt = (
                    "Classify the user's sentiment in this message as 'positive', 'neutral', or 'negative'. "
                    'Return JSON: {"sentiment": "positive|neutral|negative", "confidence": 0.0-1.0, "rationale": "short reason"}\n\n'
                    f"Message: {text[:1000]}"
                )
                parsed, _, _, _, _ = gemini.generate_json(prompt)
                if parsed.get("sentiment") in {"positive", "neutral", "negative"}:
                    sentiment = parsed["sentiment"]
                    confidence = float(parsed.get("confidence", 0.8))
                    rationale = str(parsed.get("rationale", "AI evaluated"))
            except Exception:
                pass
        else:
            low = text.lower()
            if any(w in low for w in ["thanks", "great", "awesome", "helpful", "love", "good"]):
                sentiment = "positive"
            elif any(w in low for w in ["bad", "wrong", "error", "useless", "terrible", "hate"]):
                sentiment = "negative"

    record = SentimentEvaluation(
        user_id=user_id,
        conversation_id=conversation_id,
        message_id=message_id,
        sentiment=sentiment,
        confidence=confidence,
        rationale=rationale,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_analytics_summary(db: Session, user_id: str) -> Dict[str, Any]:
    total_conversations = db.query(Conversation).filter(Conversation.user_id == user_id).count()
    total_messages = db.query(Message).filter(Message.user_id == user_id).count()

    cat_rows = (
        db.query(Conversation.category, func.count(Conversation.id))
        .filter(Conversation.user_id == user_id)
        .group_by(Conversation.category)
        .all()
    )
    questions_by_category = [{"category": c or "general", "count": n} for c, n in cat_rows]

    fb_rows = (
        db.query(Feedback.rating, func.count(Feedback.id))
        .filter(Feedback.user_id == user_id)
        .group_by(Feedback.rating)
        .all()
    )
    human_feedback_distribution = [{"rating": r, "count": n} for r, n in fb_rows]

    sent_rows = (
        db.query(SentimentEvaluation.sentiment, func.count(SentimentEvaluation.id))
        .filter(SentimentEvaluation.user_id == user_id)
        .group_by(SentimentEvaluation.sentiment)
        .all()
    )
    ai_sentiment_distribution = [{"sentiment": s, "count": n} for s, n in sent_rows]

    tok_agg = (
        db.query(
            func.coalesce(func.sum(TokenUsage.input_tokens), 0),
            func.coalesce(func.sum(TokenUsage.output_tokens), 0),
            func.coalesce(func.sum(TokenUsage.estimated_cost_usd), 0),
            func.coalesce(func.avg(TokenUsage.duration_ms), 0),
        )
        .filter(TokenUsage.user_id == user_id)
        .first()
    )
    in_tok, out_tok, total_cost, avg_ms = tok_agg if tok_agg else (0, 0, 0, 0)

    return {
        "total_conversations": total_conversations,
        "total_messages": total_messages,
        "questions_by_category": questions_by_category,
        "human_feedback_distribution": human_feedback_distribution,
        "ai_sentiment_distribution": ai_sentiment_distribution,
        "tokens": {
            "input_tokens": int(in_tok or 0),
            "output_tokens": int(out_tok or 0),
            "total_tokens": int((in_tok or 0) + (out_tok or 0)),
            "estimated_cost_usd": round(float(total_cost or 0), 6),
        },
        "avg_response_time_ms": round(float(avg_ms or 0), 2),
    }


def get_detailed_analytics(
    db: Session,
    user_id: str,
    days: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> Dict[str, Any]:
    start_dt, end_dt = resolve_date_range(days=days, start_date=start_date, end_date=end_date)

    conv_q = db.query(Conversation).filter(Conversation.user_id == user_id)
    msg_q = db.query(Message).filter(Message.user_id == user_id)
    fb_q = db.query(Feedback).filter(Feedback.user_id == user_id)
    sent_q = db.query(SentimentEvaluation).filter(SentimentEvaluation.user_id == user_id)
    tok_q = db.query(TokenUsage).filter(TokenUsage.user_id == user_id)

    if start_dt:
        conv_q = conv_q.filter(Conversation.created_at >= start_dt)
        msg_q = msg_q.filter(Message.created_at >= start_dt)
        fb_q = fb_q.filter(Feedback.created_at >= start_dt)
        sent_q = sent_q.filter(SentimentEvaluation.created_at >= start_dt)
        tok_q = tok_q.filter(TokenUsage.created_at >= start_dt)
    if end_dt:
        conv_q = conv_q.filter(Conversation.created_at <= end_dt)
        msg_q = msg_q.filter(Message.created_at <= end_dt)
        fb_q = fb_q.filter(Feedback.created_at <= end_dt)
        sent_q = sent_q.filter(SentimentEvaluation.created_at <= end_dt)
        tok_q = tok_q.filter(TokenUsage.created_at <= end_dt)

    convs = conv_q.all()
    msgs = msg_q.all()
    fbs = fb_q.all()
    sents = sent_q.all()
    toks = tok_q.all()

    total_convs = len(convs)
    total_msgs = len(msgs)
    avg_msgs_per_conv = round(total_msgs / total_convs, 2) if total_convs else 0.0

    # Daily conversation volume
    daily_conv_map: Dict[str, int] = defaultdict(int)
    cat_map: Dict[str, int] = defaultdict(int)
    for c in convs:
        day_key = c.created_at.strftime("%Y-%m-%d")
        daily_conv_map[day_key] += 1
        cat_map[c.category or "general"] += 1

    daily_conversations = [
        {"date": k, "count": v} for k, v in sorted(daily_conv_map.items())
    ]
    categories = [{"category": k, "count": v} for k, v in sorted(cat_map.items(), key=lambda x: -x[1])]

    # Human feedback (strictly separate from AI sentiment)
    fb_counts = {"happy": 0, "neutral": 0, "not_happy": 0}
    for f in fbs:
        if f.rating in fb_counts:
            fb_counts[f.rating] += 1
    total_fb = sum(fb_counts.values())
    satisfaction_pct = round((fb_counts["happy"] / total_fb) * 100, 2) if total_fb else 0.0
    assistant_msgs = sum(1 for m in msgs if m.role == "assistant")
    feedback_response_rate = round((total_fb / assistant_msgs) * 100, 2) if assistant_msgs else 0.0

    human_feedback = [
        {
            "rating": k,
            "count": v,
            "percentage": round((v / total_fb) * 100, 2) if total_fb else 0.0,
        }
        for k, v in fb_counts.items()
    ]

    # AI-inferred sentiment
    sent_counts = {"positive": 0, "neutral": 0, "negative": 0}
    daily_sent_map: Dict[str, Dict[str, int]] = defaultdict(lambda: {"positive": 0, "neutral": 0, "negative": 0})
    for s in sents:
        if s.sentiment in sent_counts:
            sent_counts[s.sentiment] += 1
            day_key = s.created_at.strftime("%Y-%m-%d")
            daily_sent_map[day_key][s.sentiment] += 1

    ai_sentiment = [{"sentiment": k, "count": v} for k, v in sent_counts.items()]
    sentiment_trend = [
        {"date": k, **v} for k, v in sorted(daily_sent_map.items())
    ]

    # Token & Cost analytics
    in_tok = sum(t.input_tokens for t in toks)
    out_tok = sum(t.output_tokens for t in toks)
    tot_tok = in_tok + out_tok
    tot_cost = round(sum(float(t.estimated_cost_usd or 0) for t in toks), 6)
    avg_tok_req = round(tot_tok / len(toks), 2) if toks else 0.0
    avg_cost_conv = round(tot_cost / total_convs, 6) if total_convs else 0.0
    avg_resp_ms = round(sum(t.duration_ms for t in toks) / len(toks), 2) if toks else 0.0

    daily_tok_map: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
    )
    model_map: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "requests": 0}
    )
    for t in toks:
        day_key = t.created_at.strftime("%Y-%m-%d")
        daily_tok_map[day_key]["input_tokens"] += t.input_tokens
        daily_tok_map[day_key]["output_tokens"] += t.output_tokens
        daily_tok_map[day_key]["cost_usd"] = round(
            daily_tok_map[day_key]["cost_usd"] + float(t.estimated_cost_usd or 0), 6
        )
        m = model_map[t.model_name]
        m["input_tokens"] += t.input_tokens
        m["output_tokens"] += t.output_tokens
        m["cost_usd"] = round(m["cost_usd"] + float(t.estimated_cost_usd or 0), 6)
        m["requests"] += 1

    daily_tokens = [{"date": k, **v} for k, v in sorted(daily_tok_map.items())]
    model_breakdown = [{"model": k, **v} for k, v in model_map.items()]

    # Evidence-based insights
    insights: List[str] = []
    if categories:
        top_cat = categories[0]
        insights.append(f"Most common question category: '{top_cat['category']}' ({top_cat['count']} conversations).")
    if total_fb > 0:
        insights.append(f"User satisfaction is {satisfaction_pct}% across {total_fb} explicit feedback submissions.")
    if tot_tok > 0:
        insights.append(f"Average token consumption is {avg_tok_req} tokens per request (${tot_cost:.5f} total estimated).")

    return {
        "kpis": {
            "total_conversations": total_convs,
            "total_messages": total_msgs,
            "avg_messages_per_conversation": avg_msgs_per_conv,
            "total_feedback": total_fb,
            "satisfaction_percentage": satisfaction_pct,
            "feedback_response_rate": feedback_response_rate,
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "total_tokens": tot_tok,
            "estimated_cost_usd": tot_cost,
            "avg_tokens_per_request": avg_tok_req,
            "avg_cost_per_conversation": avg_cost_conv,
            "avg_response_time_ms": avg_resp_ms,
        },
        "daily_conversations": daily_conversations,
        "categories": categories,
        "human_feedback": human_feedback,
        "ai_sentiment": ai_sentiment,
        "sentiment_trend": sentiment_trend,
        "daily_tokens": daily_tokens,
        "model_breakdown": model_breakdown,
        "insights": insights,
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }
