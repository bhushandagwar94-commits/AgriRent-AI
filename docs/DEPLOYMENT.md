# AgriRent AI — Deployment Guide

This guide covers deploying **AgriRent AI** to production using:
- **Frontend:** Vercel (Static React + Vite build)
- **Backend:** Render or Railway (Python FastAPI + Uvicorn)
- **Database:** PostgreSQL (e.g., Supabase PostgreSQL)

---

## 1. Local Development

### Backend (FastAPI)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Copy ..\.env.example to .env and configure if needed (defaults to SQLite)
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend (React + Vite)
```powershell
cd frontend
npm install
npm run dev -- --port 5173
```

---

## 2. Production Database (PostgreSQL / Supabase)
1. Create a PostgreSQL database (for example, on [Supabase](https://supabase.com/)).
2. Copy the PostgreSQL connection string (`postgresql+psycopg://...`).
3. Keep `SUPABASE_SERVICE_ROLE_KEY` and `DATABASE_URL` strictly on the backend — never expose them in `frontend/`.

---

## 3. Backend Deployment (Render / Railway)
The repository includes [`render.yaml`](../render.yaml) and [`backend/Procfile`](../backend/Procfile).

Configure these environment variables on your backend host:
- `ENVIRONMENT=production`
- `DATABASE_URL=postgresql+psycopg://<user>:<password>@<host>:<port>/<db>?sslmode=require`
- `SECRET_KEY=<strong-random-32+-char-secret>`
- `FRONTEND_ORIGIN=https://<your-vercel-domain>.vercel.app`
- `STORAGE_BACKEND=local` (or `supabase` with `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET`)

Verify health after deploy:
```text
GET https://<your-backend-url>/api/health
```
Expected response: `{"status": "ok", "service": "AgriRent AI API", "database": "connected", "environment": "production"}`.

---

## 4. Frontend Deployment (Vercel)
The repository includes [`frontend/vercel.json`](../frontend/vercel.json) for React Router SPA rewrites and [`frontend/.env.example`](../frontend/.env.example).

1. Import the repository in Vercel with **Root Directory** set to `frontend`.
2. Build Command: `npm run build` | Output Directory: `dist`.
3. Add Environment Variable:
   - `VITE_API_BASE_URL=https://<your-backend-url>`
4. Deploy and update `FRONTEND_ORIGIN` on the backend to include your Vercel URL.
