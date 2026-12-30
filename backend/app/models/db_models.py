import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Uuid,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    JSON,
)
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector
from app.core.config import get_settings
from app.core.database import Base

_settings = get_settings()
EmbeddingType = Vector(768) if _settings.is_postgres else JSON


def utcnow():
    return datetime.now(timezone.utc)


def new_uuid():
    return str(uuid.uuid4())


class Profile(Base):
    __tablename__ = "profiles"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=True)
    avatar_url = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    user_id = Column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), default="New Conversation", nullable=False)
    category = Column(String(64), default="general")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    conversation_id = Column(Uuid(as_uuid=False), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # user | assistant | system
    content = Column(Text, nullable=False)
    sources = Column(JSON, default=list)
    meta = Column("metadata", JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    conversation = relationship("Conversation", back_populates="messages")


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    title = Column(String(255), nullable=False)
    source_name = Column(String(255), nullable=False)
    content_hash = Column(String(64), unique=True, nullable=False)
    doc_metadata = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    document_id = Column(Uuid(as_uuid=False), ForeignKey("knowledge_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    section_title = Column(String(255), nullable=True)
    content = Column(Text, nullable=False)
    embedding = Column(EmbeddingType, nullable=True)  # Portable vector storage (pgvector used in Postgres)
    chunk_metadata = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    user_id = Column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id = Column(Uuid(as_uuid=False), ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(10), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    raw_text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ResumeAnalysis(Base):
    __tablename__ = "resume_analyses"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    resume_id = Column(Uuid(as_uuid=False), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    candidate_name = Column(String(255), nullable=True)
    education = Column(JSON, default=list)
    skills = Column(JSON, default=list)
    programming_languages = Column(JSON, default=list)
    frameworks = Column(JSON, default=list)
    experience = Column(JSON, default=list)
    projects = Column(JSON, default=list)
    certifications = Column(JSON, default=list)
    achievements = Column(JSON, default=list)
    summary = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class JobRecommendation(Base):
    __tablename__ = "job_recommendations"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    user_id = Column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id = Column(Uuid(as_uuid=False), ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True)
    resume_id = Column(Uuid(as_uuid=False), ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True)
    job_title = Column(String(255), nullable=False)
    company = Column(String(255), nullable=False)
    job_url = Column(Text, nullable=False)
    match_score = Column(Numeric(5, 2), nullable=False)
    matching_skills = Column(JSON, default=list)
    missing_skills = Column(JSON, default=list)
    experience_compatibility = Column(Text, nullable=True)
    reasoning = Column(Text, nullable=False)
    raw_mcp_payload = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    user_id = Column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id = Column(Uuid(as_uuid=False), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    message_id = Column(Uuid(as_uuid=False), ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, index=True)
    rating = Column(String(20), nullable=False)  # happy | neutral | not_happy
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class SentimentEvaluation(Base):
    __tablename__ = "sentiment_evaluations"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    user_id = Column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id = Column(Uuid(as_uuid=False), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    message_id = Column(Uuid(as_uuid=False), ForeignKey("messages.id", ondelete="CASCADE"), nullable=True)
    sentiment = Column(String(20), nullable=False)  # positive | neutral | negative
    confidence = Column(Numeric(4, 3), nullable=True)
    rationale = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class TokenUsage(Base):
    __tablename__ = "token_usage"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    user_id = Column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id = Column(Uuid(as_uuid=False), ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True, index=True)
    message_id = Column(Uuid(as_uuid=False), ForeignKey("messages.id", ondelete="SET NULL"), nullable=True)
    model_name = Column(String(100), nullable=False)
    stage = Column(String(64), nullable=False)
    input_tokens = Column(Integer, default=0, nullable=False)
    output_tokens = Column(Integer, default=0, nullable=False)
    is_estimated = Column(Boolean, default=False, nullable=False)
    estimated_cost_usd = Column(Numeric(12, 8), default=0, nullable=False)
    duration_ms = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AgentExecutionLog(Base):
    __tablename__ = "agent_execution_logs"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    execution_id = Column(Uuid(as_uuid=False), nullable=False, index=True)
    user_id = Column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id = Column(Uuid(as_uuid=False), ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True)
    agent_stage = Column(String(64), nullable=False)
    tool_invocation = Column(String(128), nullable=True)
    duration_ms = Column(Integer, default=0, nullable=False)
    success = Column(Boolean, default=True, nullable=False)
    token_count = Column(Integer, default=0, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class JobApplication(Base):
    __tablename__ = "job_applications"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    user_id = Column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    job_title = Column(String(255), nullable=False)
    company = Column(String(255), nullable=False)
    job_url = Column(Text, nullable=True)
    stage = Column(String(40), default="Interested", nullable=False)
    notes = Column(Text, nullable=True)
    interview_date = Column(String(64), nullable=True)
    outcome = Column(String(128), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    user_id = Column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(255), nullable=False)
    category = Column(String(64), nullable=False)
    question = Column(Text, nullable=False)
    user_answer = Column(Text, nullable=True)
    ai_feedback = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class CareerEvent(Base):
    __tablename__ = "career_events"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    user_id = Column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    event_type = Column(String(64), default="interview", nullable=False)
    event_date = Column(String(64), nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class PortfolioProject(Base):
    __tablename__ = "portfolio_projects"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    user_id = Column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    technologies = Column(JSON, default=list)
    github_url = Column(Text, nullable=True)
    demo_url = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class UserNotification(Base):
    __tablename__ = "user_notifications"

    id = Column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    user_id = Column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
