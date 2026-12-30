# Alumnx AI Companion 🚀

### Your AI-powered career intelligence and professional growth platform.

Alumnx AI Companion is an intelligent career development platform designed to help candidates understand career opportunities, discover relevant jobs, improve their resumes, prepare for interviews, and make informed career decisions.

Built around the official Alumnx Knowledge Base, Gemini AI, Supabase PostgreSQL, and the Alumnx Jobs MCP integration, the platform combines Retrieval-Augmented Generation (RAG), resume intelligence, real-time job discovery, and career analytics into one unified experience.

---

## ✨ Key Features

### 1. 🧠 AI Knowledge Assistant — RAG

An intelligent assistant grounded in the official Alumnx Knowledge Base.

- Retrieval-Augmented Generation using PostgreSQL and pgvector.
- Official Alumnx Knowledge Base containing 35 ingested chunks.
- Context-aware conversations and follow-up questions.
- Source-grounded responses with citations.
- Intent-based request orchestration.
- Token usage and AI cost tracking.
- Protection against prompt-injection attempts.

### 2. 📄 Resume Intelligence & Job Discovery

Transform your resume into actionable career insights.

- PDF and DOCX resume uploads.
- File-type validation and secure processing.
- AI-powered structured candidate profile extraction.
- Editable and deletable resume profiles.
- Live job discovery through Alumnx Jobs MCP.
- Resume-based job matching.
- Keyword-based job searches.
- Explainable job recommendations.
- AI-powered resume tailoring against target job descriptions.
- Personalised career roadmap generation.

**Alumnx Jobs MCP tools integrated:**
- `search_jobs_by_resume`
- `search_jobs_by_keyword`

### 3. 📊 Analytics & Observability

A data-driven dashboard for understanding platform usage and AI performance.

- Conversation analytics.
- Category-wise usage insights.
- Sentiment analysis.
- Human feedback analytics.
- Token consumption tracking.
- AI cost monitoring.
- Date-based filtering.
- Execution latency and success monitoring.
- Model usage and observability metrics.

Human-submitted feedback is maintained separately from AI-inferred sentiment.

### 4. 🎯 Advanced Career Intelligence

Beyond resume analysis and job discovery, the platform provides an integrated career workspace.

| Feature | Description |
|---|---|
| Application Tracker | Manage and monitor job applications. |
| AI Interview Coach | Practise interview questions and receive feedback. |
| Career Calendar | Organise career activities and important events. |
| Portfolio Workspace | Maintain and manage professional projects. |
| Career Copilot | Receive career guidance grounded in persisted user information. |
| Career Readiness | Evaluate readiness across multiple career dimensions. |
| Resume Tailoring Studio | Compare a resume against a target job description. |
| Follow-up Email Drafts | Generate personalised follow-up and thank-you emails for review. |
| Career Intelligence Reports | Generate downloadable PDF career reports. |
| Global Search | Search across career workspace information. |

### 5. 🤖 Intelligent AI Model Routing

The application uses a controlled primary and fallback model strategy.

- **Primary model:** Gemini Helium (`gemini-helium`)
- **Fallback model:** Gemini 4 Hydrogen (`gemini-4-hydrogen`)
- Controlled retries for retryable errors.
- Fallback is not triggered for non-retryable client or authentication errors.
- Tracks the model used and whether fallback was required.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    U["User"] --> FE["Next.js Frontend"]
    FE --> API["FastAPI Backend"]

    API --> AUTH["Authentication and Authorization"]
    API --> ORCH["Unified Intent Orchestrator"]

    ORCH --> RAG["RAG Knowledge Assistant"]
    ORCH --> RES["Resume Intelligence"]
    ORCH --> CAREER["Career Intelligence"]
    ORCH --> ANALYTICS["Analytics and Observability"]

    RAG --> DB[("Supabase PostgreSQL + pgvector")]

    RES --> GEMINI["Gemini AI"]
    RES --> MCP["Alumnx Jobs MCP"]

    CAREER --> GEMINI
    CAREER --> DB

    ANALYTICS --> DB

    GEMINI --> PRIMARY["Gemini Helium - Primary"]
    GEMINI --> FALLBACK["Gemini 4 Hydrogen - Fallback"]
```

### Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js 16, React, TypeScript |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| AI | Google Gemini |
| AI Orchestration | Custom intent orchestration |
| Database | Supabase PostgreSQL |
| Vector Search | pgvector |
| Job Integration | Alumnx Jobs MCP |
| Analytics | Recharts |
| Document Processing | PDF and DOCX extraction |
| PDF Reports | PyMuPDF |
| Deployment | Vercel and Render |

---

## 📁 Project Structure

```text
alumnx-ai-companion/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── routes/
│   │   ├── services/
│   │   ├── models/
│   │   └── ...
│   ├── tests/
│   ├── render.yaml
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   └── lib/
│   ├── package.json
│   └── ...
│
├── database/
│   ├── 001_initial_schema.sql
│   └── 002_career_features.sql
│
├── .env.example
├── .gitignore
├── DEPLOYMENT_GUIDE.md
├── DEMO_CHECKLIST.md
├── FINAL_QA_REPORT.md
├── RAG_EVALUATION_REPORT.md
├── RESUME_JOB_MATCHING_REPORT.md
└── ANALYTICS_DASHBOARD_REPORT.md
```

*Directory names may be adjusted to match the final published repository.*

---

## ⚙️ Local Setup

### Prerequisites

- Python 3.11 or compatible project-supported version.
- Node.js and npm.
- Supabase project with PostgreSQL and pgvector.
- Google Gemini API access.
- Alumnx Jobs MCP access.

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/alumnx-ai-companion.git
cd alumnx-ai-companion
```

### 2. Backend setup

```powershell
cd backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Configure the backend environment variables using the supplied `.env.example`.

The configuration includes credentials and connection settings for:

- Supabase.
- Gemini API.
- Alumnx Jobs MCP.
- Authentication and application configuration.

Never commit actual credentials or private environment files.

Start the backend:

```powershell
& ".\.venv\Scripts\uvicorn.exe" app.main:app --reload --port 8000
```

Backend health endpoint:

```text
http://localhost:8000/api/health
```

### 3. Frontend setup

Open another terminal:

```powershell
cd frontend

npm install
```

Configure the frontend environment file with the backend API URL.

Start the development server:

```powershell
npm.cmd run dev -- -p 3001
```

Open the application:

**http://localhost:3001**

---

## 🧪 Testing & Quality Assurance

The project has undergone backend regression testing, RAG evaluation, frontend linting, and production build verification.

### Reported test results

| Test suite | Result |
|---|---:|
| API + Analytics Phase 4 + Master E2E | 11/11 passed |
| Career Features | 2/2 passed |
| RAG Evaluation | 1/1 passed |
| **Total** | **14/14 passed** |

The RAG evaluation function includes a nine-case internal evaluation covering knowledge questions, conversational context, and prompt-injection handling.

### Run backend tests

```powershell
cd backend

python -m pytest tests/test_api.py tests/test_analytics_phase4.py tests/test_master_e2e.py -v

python -m pytest tests/test_career_features.py -v

python -m pytest tests/test_rag_eval.py -v
```

### Run frontend checks

```powershell
cd frontend

npm.cmd run lint

npm.cmd run build
```

**Reported frontend verification:**
- ESLint: 0 errors.
- Next.js production build: passed.
- TypeScript production compilation: passed.

Test results above reflect the reported verification run; they are not a guarantee that every future environment or deployment will pass.

---

## 🚀 Deployment

The application is designed for deployment using:

| Component | Platform |
|---|---|
| Frontend | Vercel |
| Backend | Render |
| Database | Supabase |
| AI Services | Google Gemini |
| Job Discovery | Alumnx Jobs MCP |

Refer to:

- `DEPLOYMENT_GUIDE.md`
- `DEMO_CHECKLIST.md`

After deployment, verify backend health, authentication, database connectivity, Gemini responses, MCP job discovery, and the complete user-facing workflows.

---

## 🔐 Security Considerations

- Validate uploaded document types and file contents.
- Keep API keys and service credentials outside source control.
- Enforce authenticated access to user-specific resources.
- Maintain user-level data isolation.
- Avoid exposing internal MCP connection URLs.
- Separate human feedback from inferred AI sentiment.
- Use controlled model fallback and error handling.
- Never automatically send AI-generated follow-up emails without user approval.

---

## 🌟 Product Vision

Alumnx AI Companion aims to bring knowledge discovery, resume intelligence, job matching, interview preparation, and career planning together in a single AI-powered workspace.

Rather than treating these as disconnected tools, the platform uses a unified orchestration layer and persistent career context to make the experience more connected, explainable, and actionable.

**From understanding opportunities to becoming career-ready — one intelligent workspace.**

---

## 👨‍💻 Project Information

**Project:** Alumnx AI Companion  
**Category:** AI / Machine Learning / Full-Stack Development  
**Core Areas:** RAG, LLM Integration, Resume Intelligence, MCP, Career Analytics  
**Status:** Feature-complete implementation; deployment verification pending.

**Repository:** `https://github.com/YOUR_USERNAME/alumnx-ai-companion`

---

*Built for the Alumnx AI FDE Talent Hunt.*
