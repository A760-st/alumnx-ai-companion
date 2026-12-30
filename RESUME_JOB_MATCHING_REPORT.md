# Resume Intelligence & Alumnx Job Matching Report

**Date:** 2026-12-30

## 1. Architecture Implemented
- **Resume Upload & Validation (`backend/app/api/routes/resume.py`, `backend/app/services/resume_service.py`)**:
  - Supports `.pdf` (`PyMuPDF`) and `.docx` (`python-docx`).
  - Validates both file extension and actual magic bytes (`%PDF-` for PDF, `PK\x03\x04` for DOCX), rejects empty/oversized files (`MAX_UPLOAD_SIZE_MB`), and does not retain uploaded files on disk.
- **Profile Extraction (`resume_service.py`)**:
  - Extracts structured candidate profile via Gemini JSON mode, with a deterministic fallback if Gemini is unavailable.
- **Alumnx Jobs MCP Integration (`backend/app/services/mcp_service.py`)**:
  - Connects to `ALUMNX_MCP_URL` via JSON-RPC (`tools/call`) with `Accept: application/json, text/event-stream`.
  - Uses only `search_jobs_by_resume` (`resumeText`, `topN`) and `search_jobs_by_keyword` (`keyword`, `topN`). Never calls `post_job`.
  - Handles `401/403` auth errors, timeouts, and unavailable services gracefully without exposing `ALUMNX_MCP_URL`.
- **Intelligent Job Matching (`backend/app/services/job_matching_service.py`)**:
  - Computes transparent skill-overlap match scores, identifies matching and missing skills, evaluates experience compatibility, preserves original `job_url`, and generates concise Gemini explanations.

## 2. Test Results
- **Backend API & Integration Suite (`pytest tests/test_api.py -v`)**: **5/5 PASSED** in 89.72s against live Supabase PostgreSQL + Gemini + Alumnx MCP:
  - `test_health` — PASSED
  - `test_knowledge_ingest_and_chat_rag` — PASSED
  - `test_user_isolation` — PASSED
  - `test_feedback_and_analytics` — PASSED
  - `test_resume_upload_docx` — PASSED
- **Live MCP Verification**:
  - `tools/list` on `ALUMNX_MCP_URL` returned `200 OK` with verified schemas for `search_jobs_by_resume` and `search_jobs_by_keyword`.
  - `search_jobs_by_keyword("engineer", top_n=3)` returned `STATUS: ok, ERR: None`.
- **Frontend**:
  - `npm.cmd run build` (Next.js 16.5.3) and `npm.cmd run lint` (ESLint) both **PASSED** with 0 errors.

## 3. Security Measures
- `ALUMNX_MCP_URL` is stored only in backend `.env` and never exposed to the frontend or logged in error messages.
- User-level isolation enforced on `resumes`, `resume_analyses`, and `job_recommendations` via `user_id` filtering and Supabase RLS.
