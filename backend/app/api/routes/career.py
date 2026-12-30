from typing import List, Optional
import fitz
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.db_models import (
    CareerEvent,
    Conversation,
    InterviewSession,
    JobApplication,
    PortfolioProject,
    Profile,
    Resume,
    ResumeAnalysis,
    UserNotification,
)
from app.services.gemini_service import GeminiService

router = APIRouter()


class ApplicationCreate(BaseModel):
    job_title: str
    company: str
    job_url: Optional[str] = None
    stage: str = "Interested"
    notes: Optional[str] = None
    interview_date: Optional[str] = None


class ApplicationUpdate(BaseModel):
    stage: Optional[str] = None
    notes: Optional[str] = None
    interview_date: Optional[str] = None
    outcome: Optional[str] = None


@router.get("/applications")
def list_applications(user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(JobApplication)
        .filter(JobApplication.user_id == user.id)
        .order_by(JobApplication.updated_at.desc())
        .all()
    )


@router.post("/applications")
def create_application(
    body: ApplicationCreate,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_rec = JobApplication(
        user_id=user.id,
        job_title=body.job_title,
        company=body.company,
        job_url=body.job_url,
        stage=body.stage,
        notes=body.notes,
        interview_date=body.interview_date,
    )
    db.add(app_rec)
    db.commit()
    db.refresh(app_rec)
    return app_rec


@router.patch("/applications/{app_id}")
def update_application(
    app_id: str,
    body: ApplicationUpdate,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_rec = (
        db.query(JobApplication)
        .filter(JobApplication.id == app_id, JobApplication.user_id == user.id)
        .first()
    )
    if not app_rec:
        raise HTTPException(status_code=404, detail="Application not found")
    if body.stage is not None:
        app_rec.stage = body.stage
    if body.notes is not None:
        app_rec.notes = body.notes
    if body.interview_date is not None:
        app_rec.interview_date = body.interview_date
    if body.outcome is not None:
        app_rec.outcome = body.outcome
    db.commit()
    db.refresh(app_rec)
    return app_rec


@router.delete("/applications/{app_id}")
def delete_application(
    app_id: str,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_rec = (
        db.query(JobApplication)
        .filter(JobApplication.id == app_id, JobApplication.user_id == user.id)
        .first()
    )
    if not app_rec:
        raise HTTPException(status_code=404, detail="Application not found")
    db.delete(app_rec)
    db.commit()
    return {"deleted": True}


class InterviewQuestionReq(BaseModel):
    role: str
    category: str = "technical"


class InterviewEvalReq(BaseModel):
    session_id: str
    user_answer: str


@router.post("/interview/question")
def generate_interview_question(
    body: InterviewQuestionReq,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    gemini = GeminiService()
    if gemini.is_configured:
        try:
            q_text, _, _, _, _ = gemini.generate_text(
                f"Generate 1 realistic {body.category} interview question for a {body.role} candidate. Return only the question.",
                temperature=0.4,
            )
        except Exception:
            q_text = f"Explain a challenging {body.category} problem you solved relevant to {body.role}."
    else:
        q_text = f"Explain a challenging {body.category} problem you solved relevant to {body.role}."

    session = InterviewSession(
        user_id=user.id,
        role=body.role,
        category=body.category,
        question=q_text.strip(),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.post("/interview/evaluate")
def evaluate_interview_answer(
    body: InterviewEvalReq,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == body.session_id, InterviewSession.user_id == user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")

    gemini = GeminiService()
    if gemini.is_configured:
        try:
            feedback, _, _, _, _ = gemini.generate_text(
                f"Role: {session.role}\nQuestion: {session.question}\nCandidate Answer: {body.user_answer}\n"
                "Evaluate relevance, technical accuracy, clarity, and suggest improvements without inventing achievements.",
                temperature=0.2,
            )
        except Exception:
            feedback = "Answer recorded. AI evaluation is temporarily unavailable; please retry shortly."
    else:
        feedback = "Answer recorded. Configure GEMINI_API_KEY for AI evaluation."

    session.user_answer = body.user_answer
    session.ai_feedback = feedback.strip()
    db.commit()
    db.refresh(session)
    return session


@router.get("/interview/sessions")
def list_interview_sessions(user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == user.id)
        .order_by(InterviewSession.created_at.desc())
        .all()
    )


class EventCreate(BaseModel):
    title: str
    event_type: str = "interview"
    event_date: str
    notes: Optional[str] = None


@router.get("/calendar")
def list_events(user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(CareerEvent)
        .filter(CareerEvent.user_id == user.id)
        .order_by(CareerEvent.event_date.asc())
        .all()
    )


@router.post("/calendar")
def create_event(
    body: EventCreate,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ev = CareerEvent(
        user_id=user.id,
        title=body.title,
        event_type=body.event_type,
        event_date=body.event_date,
        notes=body.notes,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev


@router.delete("/calendar/{event_id}")
def delete_event(
    event_id: str,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ev = db.query(CareerEvent).filter(CareerEvent.id == event_id, CareerEvent.user_id == user.id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    db.delete(ev)
    db.commit()
    return {"deleted": True}


class PortfolioCreate(BaseModel):
    title: str
    description: str
    technologies: List[str] = []
    github_url: Optional[str] = None
    demo_url: Optional[str] = None


@router.get("/portfolio")
def list_portfolio(user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(PortfolioProject)
        .filter(PortfolioProject.user_id == user.id)
        .order_by(PortfolioProject.created_at.desc())
        .all()
    )


@router.post("/portfolio")
def create_portfolio(
    body: PortfolioCreate,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = PortfolioProject(
        user_id=user.id,
        title=body.title,
        description=body.description,
        technologies=body.technologies,
        github_url=body.github_url,
        demo_url=body.demo_url,
    )
    db.add(proj)
    db.commit()
    db.refresh(proj)
    return proj


@router.delete("/portfolio/{proj_id}")
def delete_portfolio(
    proj_id: str,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = (
        db.query(PortfolioProject)
        .filter(PortfolioProject.id == proj_id, PortfolioProject.user_id == user.id)
        .first()
    )
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(proj)
    db.commit()
    return {"deleted": True}


@router.get("/notifications")
def list_notifications(user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(UserNotification)
        .filter(UserNotification.user_id == user.id)
        .order_by(UserNotification.created_at.desc())
        .limit(50)
        .all()
    )


@router.get("/search")
def global_search(
    q: str = Query(..., min_length=1),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    term = f"%{q.lower()}%"
    convs = db.query(Conversation).filter(Conversation.user_id == user.id, Conversation.title.ilike(term)).all()
    resumes = db.query(Resume).filter(Resume.user_id == user.id, Resume.filename.ilike(term)).all()
    apps = db.query(JobApplication).filter(JobApplication.user_id == user.id, JobApplication.job_title.ilike(term)).all()
    projects = db.query(PortfolioProject).filter(PortfolioProject.user_id == user.id, PortfolioProject.title.ilike(term)).all()
    return {
        "conversations": [{"id": c.id, "title": c.title} for c in convs],
        "resumes": [{"id": r.id, "filename": r.filename} for r in resumes],
        "applications": [{"id": a.id, "job_title": a.job_title, "company": a.company} for a in apps],
        "portfolio": [{"id": p.id, "title": p.title} for p in projects],
    }


class CopilotRequest(BaseModel):
    question: str


@router.post("/copilot")
def career_copilot(
    body: CopilotRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Unified AI Career Copilot using only the authenticated user's persisted context."""
    analysis = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.user_id == user.id)
        .order_by(ResumeAnalysis.created_at.desc())
        .first()
    )
    apps = db.query(JobApplication).filter(JobApplication.user_id == user.id).limit(10).all()
    projects = db.query(PortfolioProject).filter(PortfolioProject.user_id == user.id).limit(10).all()
    sessions = db.query(InterviewSession).filter(InterviewSession.user_id == user.id).limit(5).all()

    ctx = {
        "skills": analysis.skills if analysis else [],
        "applications": [{"title": a.job_title, "company": a.company, "stage": a.stage} for a in apps],
        "projects": [{"title": p.title, "technologies": p.technologies} for p in projects],
        "interview_sessions": len(sessions),
    }

    gemini = GeminiService()
    answer, in_tok, out_tok, _, _ = gemini.generate_text(
        f"USER CONTEXT:\n{ctx}\n\nQUESTION:\n{body.question}\n\n"
        "Answer using ONLY the provided user context. Never invent employment history or achievements.",
        temperature=0.2,
    )
    return {
        "answer": answer,
        "model_used": gemini.last_model_used,
        "fallback_used": gemini.fallback_used,
        "tokens": in_tok + out_tok,
    }


@router.get("/readiness")
def career_readiness(user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    """Evidence-based career readiness assessment across 5 dimensions."""
    has_resume = db.query(Resume).filter(Resume.user_id == user.id).count() > 0
    analysis = db.query(ResumeAnalysis).filter(ResumeAnalysis.user_id == user.id).first()
    skills_count = len(analysis.skills) if analysis and analysis.skills else 0
    projects_count = db.query(PortfolioProject).filter(PortfolioProject.user_id == user.id).count()
    interviews_count = db.query(InterviewSession).filter(InterviewSession.user_id == user.id).count()
    apps_count = db.query(JobApplication).filter(JobApplication.user_id == user.id).count()

    return {
        "note": "Evidence-based readiness indicators (not a hiring probability prediction).",
        "dimensions": {
            "resume_uploaded": has_resume,
            "demonstrated_skills_count": skills_count,
            "portfolio_projects_count": projects_count,
            "interview_sessions_completed": interviews_count,
            "tracked_applications_count": apps_count,
        },
    }


class FollowupRequest(BaseModel):
    draft_type: str = "application_followup"


@router.post("/applications/{app_id}/followup")
def draft_application_followup(
    app_id: str,
    body: FollowupRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_rec = (
        db.query(JobApplication)
        .filter(JobApplication.id == app_id, JobApplication.user_id == user.id)
        .first()
    )
    if not app_rec:
        raise HTTPException(status_code=404, detail="Application not found")

    gemini = GeminiService()
    draft, _, _, _, _ = gemini.generate_text(
        f"Draft a polite, concise {body.draft_type} email for {app_rec.job_title} at {app_rec.company} "
        f"(current stage: {app_rec.stage}). Leave placeholders for sender signature.",
        temperature=0.3,
    )
    return {"draft": draft, "model_used": gemini.last_model_used, "auto_sent": False}


class TailorRequest(BaseModel):
    resume_id: str
    job_title: str
    job_description: str


@router.post("/resume/tailor")
def tailor_resume(
    body: TailorRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.resume_id == body.resume_id, ResumeAnalysis.user_id == user.id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=404, detail="Resume analysis not found")

    gemini = GeminiService()
    prompt = (
        f"Candidate Skills: {analysis.skills}\nSummary: {analysis.summary}\n"
        f"Target Job: {body.job_title}\nJob Description: {body.job_description[:2000]}\n\n"
        "Suggest 3 specific wording improvements for the candidate's summary/skills to align with the job. "
        "NEVER invent qualifications, employment, or achievements."
    )
    suggestions, _, _, _, _ = gemini.generate_text(prompt, temperature=0.2)
    return {
        "resume_id": body.resume_id,
        "original_summary": analysis.summary or "",
        "suggested_improvements": suggestions.strip(),
        "model_used": gemini.last_model_used,
        "fallback_used": gemini.fallback_used,
    }


@router.get("/report/pdf")
def export_career_report_pdf(
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = db.query(ResumeAnalysis).filter(ResumeAnalysis.user_id == user.id).first()
    apps = db.query(JobApplication).filter(JobApplication.user_id == user.id).all()
    projects = db.query(PortfolioProject).filter(PortfolioProject.user_id == user.id).all()
    interviews = db.query(InterviewSession).filter(InterviewSession.user_id == user.id).all()

    doc = fitz.open()
    page = doc.new_page()
    lines = [
        "Alumnx AI Companion — Career Intelligence Report",
        f"User: {user.email}",
        "",
        f"Skills: {', '.join(analysis.skills) if analysis and analysis.skills else 'None recorded'}",
        f"Tracked Applications: {len(apps)}",
        f"Portfolio Projects: {len(projects)}",
        f"Interview Sessions: {len(interviews)}",
    ]
    page.insert_text((50, 60), "\n".join(lines), fontsize=11)
    pdf_bytes = doc.tobytes()
    doc.close()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=alumnx_career_report.pdf"},
    )


@router.get("/applications/insights")
def application_insights(
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    apps = db.query(JobApplication).filter(JobApplication.user_id == user.id).all()
    stage_counts = {}
    for a in apps:
        stage_counts[a.stage] = stage_counts.get(a.stage, 0) + 1
    return {
        "total_applications": len(apps),
        "stage_distribution": stage_counts,
        "upcoming_interviews": [
            {"id": a.id, "job_title": a.job_title, "company": a.company, "interview_date": a.interview_date}
            for a in apps
            if a.interview_date
        ],
    }
