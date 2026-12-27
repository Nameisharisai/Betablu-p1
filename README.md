# BetaBlu — AI workspace prototype

An early full-stack experiment in building a single workspace for AI chat, coding assistance, research, and configurable agents.

The project explores how a web interface and an API backend can coordinate model providers and product workflows. It is a work in progress, not a production-ready service.

## What's in the repository

- Next.js frontend with a landing page, authentication and dashboard routes.
- React components for chat, a Monaco-based code editor, and navigation.
- FastAPI backend organized around REST routes and a chat WebSocket endpoint.
- Service modules for model integrations, SQLAlchemy/PostgreSQL, external integrations, and payments.

## Architecture

```text
 Next.js / TypeScript frontend
        | REST + WebSocket
        v
     FastAPI backend
        |
        +-- AI provider services / LangChain
        +-- SQLAlchemy / PostgreSQL
        +-- Integration and payment service experiments
```

| Layer | Technologies |
| --- | --- |
| Frontend | Next.js, React, TypeScript, Tailwind CSS, Monaco |
| Backend | Python, FastAPI, Uvicorn |
| Persistence | SQLAlchemy, PostgreSQL |
| AI | LangChain and model-provider integrations |

## Repository layout

```text
frontend/
  app/          Pages and routes
  components/   Chat, editor, and UI components
  lib/          Frontend integration code
backend/
  app/          API and WebSocket entry points
  models/       Data models
  services/     AI, database, and integrations
  config/       Configuration
  requirements.txt
```

## Getting started

Use separate development environments for the frontend and backend.

**Frontend**

```bash
cd frontend
npm install
npm run dev
```

**Backend**

```bash
cd backend
python -m venv .venv
# Activate the environment using your operating system's shell.
pip install -r requirements.txt
```

The backend entry point is `backend/app/main.py`. It requires application configuration, a database connection, and compatible provider dependencies before it can be run. The frontend also requires working API and WebSocket endpoints. Review and configure these integrations locally; never commit provider credentials.

## Current status

- Frontend and backend code are present, but the complete integration has not been verified.
- Configuration, dependency compatibility, error handling, and test coverage need further work.
- Do not use real payment credentials or sensitive data with this prototype.
- A future milestone is a reproducible, documented local setup with automated API and UI tests.

## Author

[Harisai Karanam](https://github.com/Nameisharisai) · [LinkedIn](https://www.linkedin.com/in/harisaikaranam/)
