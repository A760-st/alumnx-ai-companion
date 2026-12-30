# Final QA Report — Alumnx AI FDE Talent Hunt

**Date:** 2026-12-30

## 1. Verified Working Features
- **Scope 1 (RAG)**: 35-chunk Alumnx Knowledge Base ingested into Supabase PostgreSQL (`document_id: b43688f4-f8d2-49ea-9d7c-40f0b33dfeab`), live Gemini (`gemini-3.5-flash-lite`) grounded Q&A, conversation persistence, and token/cost tracking.
- **Scope 2 (Resume & MCP)**: PDF/DOCX magic-byte validation and text extraction, structured candidate profile extraction, live Alumnx Jobs MCP (`search_jobs_by_resume`, `search_jobs_by_keyword`), and explainable job ranking.
- **Scope 3 (Analytics)**: 7 analytics endpoints (`/overview`, `/conversations`, `/categories`, `/sentiment`, `/feedback`, `/tokens`, `/costs`) with date-range filtering and strict separation between human feedback and AI-inferred sentiment.

## 2. Security & Reliability
- `ALUMNX_MCP_URL`, `GEMINI_API_KEY`, and `SUPABASE_SERVICE_ROLE_KEY` are strictly backend-only.
- User-level data isolation enforced across conversations, messages, resumes, feedback, and analytics.
- Per-IP rate limiting and magic-byte upload validation active.
