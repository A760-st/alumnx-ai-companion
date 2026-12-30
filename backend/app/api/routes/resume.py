from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.db_models import JobRecommendation, Profile, Resume, ResumeAnalysis
from app.schemas.api_schemas import ResumeUploadResponse
from app.services.job_matching_service import rank_and_explain_jobs
from app.services.mcp_service import AlumnxMCPClient
from app.services.resume_service import (
    analyze_resume_text,
    extract_text_from_docx,
    extract_text_from_pdf,
    validate_file_magic_bytes,
)

router = APIRouter()


@router.post("/upload", response_model=ResumeUploadResponse)
async def upload_resume(
    file: UploadFile = File(...),
    conversation_id: Optional[str] = Form(default=None),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    filename = file.filename or "resume.pdf"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in {"pdf", "docx"}:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported.")

    file_bytes = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(file_bytes) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum size of {settings.max_upload_size_mb} MB.",
        )
    if not validate_file_magic_bytes(file_bytes, ext):
        raise HTTPException(
            status_code=400,
            detail=f"File content does not match {ext.upper()} format.",
        )

    try:
        raw_text = (
            extract_text_from_pdf(file_bytes)
            if ext == "pdf"
            else extract_text_from_docx(file_bytes)
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse {ext.upper()} file: {exc}")

    if not raw_text:
        raise HTTPException(status_code=400, detail="No readable text found in the uploaded resume.")

    resume_rec = Resume(
        user_id=user.id,
        conversation_id=conversation_id,
        filename=filename,
        file_type=ext,
        file_size_bytes=len(file_bytes),
        raw_text=raw_text,
    )
    db.add(resume_rec)
    db.commit()
    db.refresh(resume_rec)

    profile = analyze_resume_text(raw_text)
    analysis_rec = ResumeAnalysis(
        resume_id=resume_rec.id,
        user_id=user.id,
        candidate_name=profile.get("candidate_name"),
        education=profile.get("education", []),
        skills=profile.get("skills", []),
        programming_languages=profile.get("programming_languages", []),
        frameworks=profile.get("frameworks", []),
        experience=profile.get("experience", []),
        projects=profile.get("projects", []),
        certifications=profile.get("certifications", []),
        achievements=profile.get("achievements", []),
        summary=profile.get("summary"),
    )
    db.add(analysis_rec)
    db.commit()

    mcp = AlumnxMCPClient()
    mcp_res = await mcp.search_jobs_by_resume(resume_text=raw_text)
    ranked_jobs = rank_and_explain_jobs(profile, mcp_res.get("jobs", []))

    saved_jobs = []
    for job in ranked_jobs:
        rec = JobRecommendation(
            user_id=user.id,
            conversation_id=conversation_id,
            resume_id=resume_rec.id,
            job_title=job["job_title"],
            company=job["company"],
            job_url=job["job_url"],
            match_score=job["match_score"],
            matching_skills=job["matching_skills"],
            missing_skills=job["missing_skills"],
            experience_compatibility=job["experience_compatibility"],
            reasoning=job["reasoning"],
            raw_mcp_payload=job["raw_mcp_payload"],
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        saved_jobs.append(rec)

    return ResumeUploadResponse(
        resume_id=resume_rec.id,
        filename=filename,
        candidate_profile=profile,
        job_recommendations=saved_jobs,
        mcp_status=mcp_res.get("status", "unknown"),
        mcp_error=mcp_res.get("error"),
    )


class ProfileUpdateRequest(BaseModel):
    candidate_name: Optional[str] = None
    skills: List[str] = []
    programming_languages: List[str] = []
    frameworks: List[str] = []
    summary: Optional[str] = None


@router.put("/{resume_id}/profile")
def update_resume_profile(
    resume_id: str,
    body: ProfileUpdateRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.resume_id == resume_id, ResumeAnalysis.user_id == user.id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=404, detail="Resume analysis not found")
    if body.candidate_name is not None:
        analysis.candidate_name = body.candidate_name
    analysis.skills = body.skills
    analysis.programming_languages = body.programming_languages
    analysis.frameworks = body.frameworks
    if body.summary is not None:
        analysis.summary = body.summary
    db.commit()
    db.refresh(analysis)
    return {"updated": True, "resume_id": resume_id, "skills": analysis.skills}


@router.delete("/{resume_id}")
def delete_resume(
    resume_id: str,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume_rec = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == user.id)
        .first()
    )
    if not resume_rec:
        raise HTTPException(status_code=404, detail="Resume not found")
    db.query(JobRecommendation).filter(
        JobRecommendation.resume_id == resume_id, JobRecommendation.user_id == user.id
    ).delete()
    db.query(ResumeAnalysis).filter(
        ResumeAnalysis.resume_id == resume_id, ResumeAnalysis.user_id == user.id
    ).delete()
    db.delete(resume_rec)
    db.commit()
    return {"deleted": True, "resume_id": resume_id}


class KeywordSearchRequest(BaseModel):
    keyword: str
    top_n: int = 10


@router.post("/search-jobs")
async def search_jobs_by_keyword_endpoint(
    body: KeywordSearchRequest,
    user: Profile = Depends(get_current_user),
):
    mcp = AlumnxMCPClient()
    return await mcp.search_jobs_by_keyword(keyword=body.keyword, top_n=body.top_n)


class RoadmapRequest(BaseModel):
    job_title: str
    missing_skills: List[str] = []


@router.post("/career-roadmap")
def generate_career_roadmap(
    body: RoadmapRequest,
    user: Profile = Depends(get_current_user),
):
    roadmap = [
        {
            "priority_skill": skill,
            "why_it_matters": f"Required for {body.job_title} based on job requirements.",
            "learning_activity": f"Complete focused hands-on documentation and exercises for {skill}.",
            "practical_project": f"Build a small end-to-end module demonstrating {skill} in a GitHub repo.",
            "status": "pending",
        }
        for skill in body.missing_skills[:5]
    ]
    return {"job_title": body.job_title, "roadmap": roadmap}
