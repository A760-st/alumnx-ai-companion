# Deployment Guide — Alumnx AI FDE Talent Hunt

## 1. Database (Supabase PostgreSQL + pgvector)
1. Run `database/001_initial_schema.sql` in the Supabase SQL Editor (with RLS enabled).
2. Copy the **Session Pooler** URI (`postgresql://...`) for `DATABASE_URL` (URL-encode `@` in passwords as `%40`).

## 2. Backend (Render)
1. Create a new **Web Service** on Render pointing to `backend/` (or use `backend/render.yaml`).
2. Set environment variables: `APP_ENV=production`, `GEMINI_API_KEY`, `GEMINI_CHAT_MODEL=gemini-3.5-flash-lite`, `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `ALUMNX_MCP_URL`, `CORS_ORIGINS=https://your-vercel-app.vercel.app`, `JWT_SECRET`.
3. Verify `GET https://<your-backend>.onrender.com/api/health` returns `{"status":"ok","database":"ok","gemini_configured":true,"mcp_configured":true}`.

## 3. Frontend (Vercel)
1. Import the repository on Vercel with Root Directory set to `frontend`.
2. Set environment variables:
   - `NEXT_PUBLIC_API_URL=https://<your-backend>.onrender.com`
   - `NEXT_PUBLIC_SUPABASE_URL=<your-supabase-url>`
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY=<your-supabase-anon-key>`
3. Deploy and verify the live URL loads and connects to the backend.
