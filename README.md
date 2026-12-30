# Inkwell — AI Writing & Research Workbench

[![React](https://img.shields.io/badge/Frontend-React%20%2B%20Vite-61DAFB?style=flat-square&logo=react&logoColor=black)](frontend/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)](backend/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](backend/requirements.txt)

Inkwell is a full-stack **React + FastAPI** prototype for natural English rewriting, PDF review, writing coaching, and arXiv-backed research scaffolding.

---

## Architecture

```mermaid
flowchart LR
  UI["React + Vite Frontend (localhost:5173)"] -->|REST API| API["FastAPI Backend (localhost:8001)"]
  API --> Rewrite["Rewrite & Coaching Pipeline"]
  API --> Research["arXiv Research Scaffold"]
  API --> PDF["PDF Review & Extraction"]
```

---

## Where to Put API Keys & Environment Variables

1. Copy `.env.example` to `.env` in the project root (or inside `backend/` / `frontend/`):
   ```bash
   cp .env.example .env
   ```
2. Add your keys in `.env` (never commit `.env` to GitHub—it is ignored by `.gitignore`):
   - `OPENAI_API_KEY` or `GEMINI_API_KEY` — Used when connecting a live LLM rewriting adapter.
   - `VITE_API_URL` — Backend URL for the React frontend (default: `http://localhost:8001`).

---

## Run Locally

### Backend (FastAPI)
```bash
cd backend
uv venv .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --port 8001
```

### Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## Verification
```bash
cd backend && .venv/bin/pytest
cd frontend && npm run build
```

---

<div align="center">

**Tags & Hashtags:**
`#everythingaddyourself` `#inkwell` `#react` `#fastapi` `#python` `#typescript` `#aiwriting` `#arxiv`

</div>
