import io
import re
from typing import Any, Dict, List
import fitz  # PyMuPDF
from docx import Document
from app.services.gemini_service import GeminiService

RESUME_EXTRACTION_PROMPT = """Extract a structured candidate profile from the following resume text.
Return ONLY valid JSON with these exact keys:
{
  "candidate_name": string or null,
  "education": list of strings,
  "skills": list of strings,
  "programming_languages": list of strings,
  "frameworks": list of strings,
  "experience": list of strings,
  "projects": list of strings,
  "certifications": list of strings,
  "achievements": list of strings,
  "summary": string
}
Do NOT fabricate any information not present in the resume text. If a field is not found, use an empty list [] or null.
"""


def validate_file_magic_bytes(file_bytes: bytes, ext: str) -> bool:
    """Validates actual file content magic bytes, not just filename extension."""
    if not file_bytes:
        return False
    if ext == "pdf":
        return file_bytes.lstrip().startswith(b"%PDF-")
    if ext == "docx":
        return file_bytes.startswith(b"PK\x03\x04")
    return False


def extract_text_from_pdf(file_bytes: bytes) -> str:
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    pages = [page.get_text("text") for page in doc]
    doc.close()
    return "\n".join(pages).strip()


def extract_text_from_docx(file_bytes: bytes) -> str:
    doc = Document(io.BytesIO(file_bytes))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n".join(paragraphs).strip()


def _fallback_extract_profile(raw_text: str) -> Dict[str, Any]:
    """Deterministic fallback when Gemini API key is not configured."""
    lines = [l.strip() for l in raw_text.splitlines() if l.strip()]
    candidate_name = lines[0][:80] if lines else None

    known_langs = ["Python", "TypeScript", "JavaScript", "Java", "C++", "Go", "SQL", "Rust"]
    known_frameworks = ["FastAPI", "Next.js", "React", "Django", "Flask", "Tailwind", "PyTorch", "LangChain"]
    found_langs = [lang for lang in known_langs if re.search(rf"\b{re.escape(lang)}\b", raw_text, re.I)]
    found_fw = [fw for fw in known_frameworks if re.search(rf"\b{re.escape(fw)}\b", raw_text, re.I)]

    return {
        "candidate_name": candidate_name,
        "education": [],
        "skills": list(dict.fromkeys(found_langs + found_fw)),
        "programming_languages": found_langs,
        "frameworks": found_fw,
        "experience": [],
        "projects": [],
        "certifications": [],
        "achievements": [],
        "summary": "Extracted via deterministic parser (set GEMINI_API_KEY for full AI profile extraction).",
    }


def analyze_resume_text(raw_text: str) -> Dict[str, Any]:
    gemini = GeminiService()
    if gemini.is_configured:
        try:
            prompt = f"{RESUME_EXTRACTION_PROMPT}\n\nRESUME TEXT:\n{raw_text[:15000]}"
            parsed, _, _, _, _ = gemini.generate_json(prompt=prompt)
            if isinstance(parsed, dict) and "skills" in parsed:
                return parsed
        except Exception:
            pass
    return _fallback_extract_profile(raw_text)
