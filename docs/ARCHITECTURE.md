# Alumnx AI FDE Talent Hunt — System Architecture

## 1. Architecture Flowchart

```mermaid
flowchart TD
    U["User (Web / Mobile Browser)"] -->|"HTTPS / Auth"| FE["Next.js Frontend (Vercel)"]
    FE -->|"REST API + JWT"| BE["FastAPI Backend (Render)"]

    subgraph Agents["Modular Agent Layer"]
        CA["Conversation Agent"]
        KRA["Knowledge Retrieval Agent"]
        RAA["Resume Analysis Agent"]
        JSA["Job Search Agent (MCP)"]
        JRA["Job Ranking Agent"]
        FSA["Feedback & Sentiment Agent"]
        TTS["Token & Cost Tracking Service"]
    end

    BE --> CA
    BE --> RAA
    BE --> FSA

    CA -->|"Semantic Query"| KRA
    KRA -->|"pgvector / Cosine Similarity"| DB[("Supabase PostgreSQL + pgvector")]
    CA -->|"Grounded Prompt + History"| GEM["Google Gemini API (gemini-2.5-flash / text-embedding-004)"]
    CA -->|"Log Usage & Cost"| TTS
    TTS --> DB

    RAA -->|"PyMuPDF / python-docx + Gemini JSON"| JSA
    JSA -->|"search_jobs_by_resume / search_jobs_by_keyword"| MCP["Alumnx Jobs MCP Server"]
    JSA --> JRA
    JRA -->|"Explainable Match Score & Reasoning"| DB

    FSA -->|"Human Feedback & AI Sentiment"| DB
    FE -->|"Analytics Dashboard (Recharts)"| BE
```

## 2. Component Responsibilities

1. **Conversation Agent (`conversation_service.py`)**: Orchestrates user queries, retrieves conversation history (strictly isolated by `user_id`), invokes RAG retrieval, enforces grounding rules, persists messages, and logs execution traces.
2. **Knowledge Retrieval Agent (`knowledge_service.py`)**: Chunks Alumnx Knowledge Base documents, prevents duplicates via SHA-256 hashing, generates Gemini embeddings, and retrieves top-k relevant chunks.
3. **Resume Analysis Agent (`resume_service.py`)**: Validates and parses PDF/DOCX resumes using PyMuPDF and `python-docx`, extracting structured candidate profiles via Gemini JSON mode.
4. **Job Search Agent (`mcp_service.py`)**: Connects securely to `ALUMNX_MCP_URL` using `search_jobs_by_resume` and `search_jobs_by_keyword` (never `post_job`).
5. **Job Ranking Agent (`job_matching_service.py`)**: Evaluates skill relevance, experience compatibility, missing qualifications, and generates explainable match scores.
6. **Feedback & Sentiment Agent (`analytics_service.py`)**: Stores explicit human feedback (`happy`, `neutral`, `not_happy`) separately from AI-evaluated sentiment (`positive`, `neutral`, `negative`).
7. **Token & Cost Tracking Service (`token_service.py`)**: Records input/output tokens, distinguishes measured vs. estimated counts, computes USD cost, and logs agent execution stages.
