from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.database import get_db
from app.schemas.api_schemas import HealthResponse
from app.services.gemini_service import GeminiService
from app.services.mcp_service import AlumnxMCPClient

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
@router.get("/api/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)):
    settings = get_settings()
    db_status = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        environment=settings.app_env,
        database=db_status,
        gemini_configured=GeminiService().is_configured,
        mcp_configured=AlumnxMCPClient().is_configured,
    )


@router.get("/api/ready")
def readiness_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"ready": True, "database": "connected"}
    except Exception as exc:
        return {"ready": False, "database": f"error: {str(exc)}"}
