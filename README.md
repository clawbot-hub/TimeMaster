# TimeMaster

A personal time management web app that helps you schedule Tasks, Events, and Projects with intelligent auto-scheduling, conflict resolution, end-of-day tracking, and browser push notifications.

## Features

- **Three item types**: Task (15–30 min), Event (multi-hour), Project (multi-phase with daily budgets)
- **Work / Personal time separation**: tasks are auto-scheduled only into matching time windows
- **Smart auto-scheduling**: conflict-free slot assignment with automatic rescheduling
- **Project tracking**: dashboard with progress %, projected completion, and at-risk alerts
- **End-of-day rollover**: incomplete tasks automatically carried to the next available slot
- **Browser push notifications**: reminders before tasks start, prompts after they end
- **OpenClaw skill**: full natural-language control via the TimeMaster skill

## Milestones

| Version | Description | Status |
|---|---|---|
| v1.0 | Local webapp (backend + frontend) | 🚧 In progress |
| v2.0 | Cloud deployment + Google Calendar sync | Planned |
| v3.0 | Mobile app (React Native / Flutter) | Planned |

## Tech Stack

- **Backend**: Python, FastAPI, SQLAlchemy, SQLite (v1), APScheduler, pywebpush
- **Frontend**: React, TypeScript, Vite, Zustand, Tailwind CSS
- **Notifications**: Web Push API + Service Worker

## Getting Started (V1 — Local)

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

API docs available at: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

App available at: http://localhost:5173

## Project Structure

```
TimeMaster/
├── backend/          # FastAPI backend
│   ├── app/
│   │   ├── models/   # SQLAlchemy ORM models
│   │   ├── schemas/  # Pydantic request/response schemas
│   │   ├── routers/  # API route handlers
│   │   ├── services/ # Business logic (scheduler, push, rollover)
│   │   └── jobs/     # APScheduler background jobs
│   └── tests/        # pytest test suite (≥85% coverage)
├── frontend/         # React + TypeScript frontend
│   └── src/
│       ├── api/      # Axios API clients
│       ├── components/
│       ├── store/    # Zustand state
│       └── hooks/
└── skill/            # OpenClaw SKILL.md
```
