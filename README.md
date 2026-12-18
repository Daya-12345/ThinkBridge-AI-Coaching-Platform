# ThinkBridge — AI-Powered Coaching Platform

ThinkBridge is a multi-user thinking and coaching platform where a **Mentor** defines coaching goals, instructions, and evaluation criteria, and a **Learner** completes structured learning activities and receives constructive, actionable feedback — mediated strictly by an AI intermediary layer with **zero direct mentor–learner messaging**.

> **Scope & Privacy Notice:** ThinkBridge is a structured thinking and coaching tool, not a diagnostic or mental-health treatment system.

## Project Structure

```text
ThinkBridge/
├── backend/    # FastAPI, SQLAlchemy, SQLite, JWT auth, Gemini/Mock AI layer, Pytest
├── frontend/   # React, Vite, TypeScript, Tailwind CSS, Recharts, Axios, Lucide
├── docs/       # Architecture & design documentation
├── README.md
└── .gitignore
```

## Quick Start

### Backend
```powershell
cd backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

### Frontend
```powershell
cd frontend
npm run dev
```

## Development Demo Credentials

> **Warning:** The following seeded accounts are **development-only demo credentials** (automatically seeded when `ENVIRONMENT` is not `production`) and must never be used in production.

| Role | Email | Password |
| :--- | :--- | :--- |
| Mentor | `mentor@thinkbridge.demo` | `Mentor@123` |
| Learner | `learner@thinkbridge.demo` | `Learner@123` |
