from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.db_models import KnowledgeDocument, Profile
from app.services.knowledge_service import ingest_document

router = APIRouter()


class IngestRequest(BaseModel):
    title: str
    source_name: str
    content: str
    force_reindex: bool = False


@router.get("/documents")
def list_documents(
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = db.query(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "title": d.title,
            "source_name": d.source_name,
            "created_at": d.created_at,
        }
        for d in docs
    ]


@router.post("/ingest")
def ingest_kb_document(
    body: IngestRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ingest_document(
        db,
        title=body.title,
        source_name=body.source_name,
        content=body.content,
        force_reindex=body.force_reindex,
    )
