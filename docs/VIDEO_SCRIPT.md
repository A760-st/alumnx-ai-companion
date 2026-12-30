# Alumnx AI FDE Talent Hunt — 2–3 Minute Demonstration Script

## 0:00 – 0:25 | Introduction & Architecture
- Introduce the **Alumnx AI FDE Assistant**: a production-ready, WhatsApp-inspired conversational platform built with Next.js, FastAPI, Supabase PostgreSQL + pgvector, Google Gemini, and Alumnx Jobs MCP.
- Highlight the 3 competition scopes: Knowledge-Based RAG Agent, Resume & MCP Job Matching, and Analytics/Feedback/Sentiment.

## 0:25 – 1:05 | Scope 1: Knowledge-Based Conversation & Grounding
- Open the chat interface and ask: *"What programs and cohorts does Alumnx AI Labs offer?"*
- Show the grounded response, clickable Knowledge Base source citations, and token/cost indicator.
- Ask an out-of-scope question to demonstrate strict grounding (*"I could not find that information in the official Alumnx Knowledge Base."*).

## 1:05 – 1:55 | Scope 2: Resume Upload & Explainable Job Recommendations
- Click the paperclip/resume upload button and upload a sample `.pdf` or `.docx` resume.
- Show the extracted candidate profile (skills, languages, frameworks) in the right-side context panel.
- Show the ranked Job Recommendation Cards from Alumnx Jobs MCP with match scores, matching/missing skills, and clickable job links.

## 1:55 – 2:35 | Scope 3: Feedback, AI Sentiment & Analytics Dashboard
- Click a feedback button (Happy / Neutral / Not Happy) on an assistant message.
- Navigate to the **Analytics** tab.
- Show real-time metrics: total conversations, human-provided feedback vs. AI-evaluated sentiment (clearly separated), token consumption, and estimated API costs.

## 2:35 – 2:50 | Closing
- Summarize security (user isolation, backend-only secrets, rate limiting) and production readiness.
