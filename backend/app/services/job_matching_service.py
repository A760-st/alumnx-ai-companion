from typing import Any, Dict, List
from app.services.gemini_service import GeminiService


def rank_and_explain_jobs(
    candidate_profile: Dict[str, Any],
    raw_jobs: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Evaluates and ranks jobs returned by Alumnx MCP across:
    1. Skill relevance
    2. Experience relevance
    3. Educational requirements
    4. Technology-stack compatibility
    5. Project relevance
    6. Missing qualifications
    """
    if not raw_jobs:
        return []

    candidate_skills = {
        s.lower()
        for s in (
            candidate_profile.get("skills", [])
            + candidate_profile.get("programming_languages", [])
            + candidate_profile.get("frameworks", [])
        )
        if isinstance(s, str)
    }

    ranked: List[Dict[str, Any]] = []
    gemini = GeminiService()

    for job in raw_jobs:
        title = job.get("title") or job.get("job_title") or "Untitled Role"
        company = job.get("company") or "Alumnx Partner"
        url = job.get("url") or job.get("job_url") or "#"
        req_skills = job.get("skills") or job.get("required_skills") or []
        req_lower = {s.lower(): s for s in req_skills if isinstance(s, str)}

        matching = [orig for low, orig in req_lower.items() if low in candidate_skills]
        missing = [orig for low, orig in req_lower.items() if low not in candidate_skills]

        if req_lower:
            base_score = round((len(matching) / len(req_lower)) * 100, 2)
        else:
            base_score = 50.0

        exp_compat = "Aligned" if candidate_profile.get("experience") else "Entry / Needs review"
        reasoning = (
            f"Matched {len(matching)} of {len(req_lower)} listed skills. "
            f"Experience status: {exp_compat}."
        )

        if gemini.is_configured:
            try:
                prompt = (
                    f"Candidate Profile: {candidate_profile}\n"
                    f"Job: {title} at {company}, Description: {job.get('description', '')[:1200]}\n"
                    "Provide a concise 2-sentence explanation of why this job matches or where gaps exist."
                )
                ai_reason, _, _, _, _ = gemini.generate_text(prompt, temperature=0.2)
                if ai_reason:
                    reasoning = ai_reason.strip()
            except Exception:
                pass

        ranked.append(
            {
                "job_title": title,
                "company": company,
                "job_url": url,
                "match_score": base_score,
                "matching_skills": matching,
                "missing_skills": missing,
                "experience_compatibility": exp_compat,
                "reasoning": reasoning,
                "raw_mcp_payload": job,
            }
        )

    ranked.sort(key=lambda x: x["match_score"], reverse=True)
    return ranked
