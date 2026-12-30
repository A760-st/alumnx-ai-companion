from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.core.database import Base, engine
from app.api.routes import analytics, auth, career, chat, health, knowledge, resume

settings = get_settings()

# Create tables automatically for local dev / SQLite; in production use Alembic/SQL migrations
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Alumnx AI FDE Agent API",
    version="1.0.0",
    description="Production-ready AI-powered conversational platform for Alumnx AI Labs",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, tags=["Health"])
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
app.include_router(knowledge.router, prefix="/api/knowledge", tags=["Knowledge Base"])
app.include_router(resume.router, prefix="/api/resumes", tags=["Resume & Jobs"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics & Feedback"])
app.include_router(career.router, prefix="/api/career", tags=["Career Platform"])
