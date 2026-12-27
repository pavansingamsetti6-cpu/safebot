# Full-Stack Chatbot

This project provides a modular, production-ready but readable chatbot stack with FastAPI backend, Next.js frontend, and SQLite database.

## Quick Start

- Backend
  - Create `.env` in `backend/` with `LLM_API_KEY=...` and optional overrides from `backend/app/config.py`.
  - Install: `pip install -r backend/requirements.txt`
  - Initialize DB: first run auto-creates tables.
  - Run: `uvicorn backend.app.main:app --reload`

- Frontend
  - Install: `npm install` in `frontend/`
  - Run: `npm run dev`

- Configure CORS origins in `backend/app/config.py` if needed.

## Environment Variables

- LLM_API_KEY, LLM_API_BASE, LLM_MODEL
- DB_PATH, SEMANTIC_SIM_THRESHOLD, ENABLE_ACCURACY_CHECK
- SAFETY_BLACKLIST, SAFETY_WHITELIST, CORS_ALLOW_ORIGINS

## Features

- Semantic deduplication with embeddings
- Regeneration for low ratings, feedback capture for 4-star, canonical 5-star
- Optional web accuracy estimation
- Analytics endpoint

See PRD and workflows in this folder for details.
