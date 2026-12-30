from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import check_rate_limit, get_current_user
from app.models.db_models import Conversation, Message, Profile
from app.schemas.api_schemas import (
    ChatRequest,
    ChatResponse,
    ConversationCreate,
    ConversationOut,
    MessageOut,
)
from app.services.analytics_service import evaluate_and_store_sentiment
from app.services.orchestrator_service import orchestrate_message

router = APIRouter(dependencies=[Depends(check_rate_limit)])


@router.get("/conversations", response_model=List[ConversationOut])
def list_conversations(
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Conversation)
        .filter(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )


@router.post("/conversations", response_model=ConversationOut)
def create_conversation(
    body: ConversationCreate,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = Conversation(
        user_id=user.id,
        title=body.title or "New Conversation",
        category=body.category or "general",
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageOut])
def get_conversation_messages(
    conversation_id: str,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
        .all()
    )


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.delete(conv)
    db.commit()
    return {"deleted": True, "conversation_id": conversation_id}


@router.post("/send", response_model=ChatResponse)
def send_message(
    body: ChatRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        result = orchestrate_message(
            db,
            user_id=user.id,
            user_text=body.message,
            conversation_id=body.conversation_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    # Independently evaluate AI sentiment on the user's message
    evaluate_and_store_sentiment(
        db,
        user_id=user.id,
        conversation_id=result["conversation_id"],
        message_id=result["user_message"].id,
        text=body.message,
    )
    return result
