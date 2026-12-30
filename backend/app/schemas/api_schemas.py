from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    environment: str
    database: str
    gemini_configured: bool
    mcp_configured: bool


class AuthTokenRequest(BaseModel):
    email: str
    full_name: Optional[str] = "Alumnx User"


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    full_name: Optional[str] = None


class ConversationCreate(BaseModel):
    title: Optional[str] = "New Conversation"
    category: Optional[str] = "general"


class ConversationOut(BaseModel):
    id: str
    title: str
    category: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SourceRef(BaseModel):
    title: str
    section: Optional[str] = None
    score: Optional[float] = None


class TokenUsageSummary(BaseModel):
    input_tokens: int
    output_tokens: int
    total_tokens: int
    is_estimated: bool
    estimated_cost_usd: float
    model_name: str
    duration_ms: int


class MessageOut(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    sources: List[Dict[str, Any]] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatRequest(BaseModel):
    conversation_id: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=8000)


class ChatResponse(BaseModel):
    conversation_id: str
    user_message: MessageOut
    assistant_message: MessageOut
    sources: List[SourceRef] = []
    token_usage: TokenUsageSummary
    execution_id: str


class FeedbackRequest(BaseModel):
    conversation_id: str
    message_id: str
    rating: Literal["happy", "neutral", "not_happy"]
    comment: Optional[str] = None


class FeedbackOut(BaseModel):
    id: str
    conversation_id: str
    message_id: str
    rating: str
    comment: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class JobRecommendationOut(BaseModel):
    id: str
    job_title: str
    company: str
    job_url: str
    match_score: float
    matching_skills: List[str]
    missing_skills: List[str]
    experience_compatibility: Optional[str]
    reasoning: str

    model_config = {"from_attributes": True}


class ResumeUploadResponse(BaseModel):
    resume_id: str
    filename: str
    candidate_profile: Dict[str, Any]
    job_recommendations: List[JobRecommendationOut]
    mcp_status: str
    mcp_error: Optional[str] = None
