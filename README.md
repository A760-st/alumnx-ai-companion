# Alumnx AI FDE Talent Hunt — Conversational AI Platform

A production-ready, WhatsApp-style AI conversational platform for **Alumnx AI Labs**, built with **Next.js (TypeScript + Tailwind CSS)**, **FastAPI (Python)**, **Supabase PostgreSQL + pgvector**, **Google Gemini**, and **Alumnx Jobs MCP**.

## Features

1. **Scope 1 — Knowledge-Based Conversational Agent (RAG)**
   - Grounded Q&A over the official Alumnx Knowledge Base with source citations.
   - Persistent, user-isolated conversation history.
   - Real-time token consumption and USD cost tracking (distinguishing measured vs. estimated).
2. **Scope 2 — Resume Analysis & Alumnx MCP Job Matching**
   - Secure PDF (`PyMuPDF`) and DOCX (`python-docx`) resume parsing.
   - Structured candidate profile extraction.
   - Live integration with Alumnx Jobs MCP (`search_jobs_by_resume`, `search_jobs_by_keyword`) and explainable job ranking.
3. **Scope 3 — Analytics, Human Feedback & AI Sentiment**
   - Explicit human feedback (`happy`, `neutral`, `not_happy`).
   - Independent AI sentiment evaluation (`positive`, `neutral`, `negative`) stored separately.
   - Interactive analytics dashboard with Recharts.

## Project Structure

- `frontend/` — Next.js App Router + TypeScript + Tailwind CSS + Lucide + Recharts
- `backend/` — FastAPI + SQLAlchemy + Pydantic + Gemini + PyMuPDF + python-docx
- `database/` — PostgreSQL + pgvector + RLS migration (`001_initial_schema.sql`)
- `docs/` — Architecture flowchart (`ARCHITECTURE.md`) and demo script (`VIDEO_SCRIPT.md`)

## Quick Start

### 1. Environment Configuration
Copy `.env.example` to `.env` and fill in your credentials (`GEMINI_API_KEY`, `DATABASE_URL`, `ALUMNX_MCP_URL`, etc.).

### 2. Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend
```bash
cd frontend
npm install
npm run dev
```

### 4. Running Tests
```bash
cd backend
.venv\Scripts\python.exe -m pytest -v
```
