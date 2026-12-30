from typing import Optional
from sqlalchemy.orm import Session
from app.models.db_models import AgentExecutionLog, TokenUsage

# Approximate Gemini 2.5 Flash pricing per 1M tokens (USD)
MODEL_PRICING_PER_1M = {
    "gemini-2.5-flash": {"input": 0.15, "output": 0.60},
    "gemini-2.0-flash": {"input": 0.10, "output": 0.40},
    "gemini-1.5-pro": {"input": 1.25, "output": 5.00},
    "text-embedding-004": {"input": 0.025, "output": 0.0},
}


def estimate_tokens(text: str) -> int:
    """Rough fallback token estimator (~4 chars per token) when API metadata is unavailable."""
    if not text:
        return 0
    return max(1, len(text) // 4)


def calculate_cost_usd(model_name: str, input_tokens: int, output_tokens: int) -> float:
    pricing = MODEL_PRICING_PER_1M.get(model_name, {"input": 0.15, "output": 0.60})
    cost = (input_tokens / 1_000_000) * pricing["input"] + (output_tokens / 1_000_000) * pricing["output"]
    return round(cost, 8)


def record_token_usage(
    db: Session,
    *,
    user_id: str,
    model_name: str,
    stage: str,
    input_tokens: int,
    output_tokens: int,
    is_estimated: bool,
    duration_ms: int,
    conversation_id: Optional[str] = None,
    message_id: Optional[str] = None,
) -> TokenUsage:
    cost = calculate_cost_usd(model_name, input_tokens, output_tokens)
    record = TokenUsage(
        user_id=user_id,
        conversation_id=conversation_id,
        message_id=message_id,
        model_name=model_name,
        stage=stage,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        is_estimated=is_estimated,
        estimated_cost_usd=cost,
        duration_ms=duration_ms,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def log_agent_execution(
    db: Session,
    *,
    execution_id: str,
    user_id: str,
    agent_stage: str,
    duration_ms: int,
    success: bool = True,
    conversation_id: Optional[str] = None,
    tool_invocation: Optional[str] = None,
    token_count: int = 0,
    error_message: Optional[str] = None,
) -> AgentExecutionLog:
    log = AgentExecutionLog(
        execution_id=execution_id,
        user_id=user_id,
        conversation_id=conversation_id,
        agent_stage=agent_stage,
        tool_invocation=tool_invocation,
        duration_ms=duration_ms,
        success=success,
        token_count=token_count,
        error_message=error_message,
    )
    db.add(log)
    db.commit()
    return log
