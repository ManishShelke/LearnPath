# LearnPath AI — Personalized AI Learning Assistant

> **Every Student Learns Differently. Your AI Should Too.**

LearnPath AI is a full-stack personalized learning platform built with **Next.js (App Router + TypeScript + Tailwind CSS v4)** and **FastAPI (Python 3.13 + SQLAlchemy + scikit-learn)**. It adapts study roadmaps, quizzes, revision queues, and resource recommendations to real student assessment evidence—never hardcoded scores or page-view time.

---

## Core Features

- **Electric Blue (`#0047FF`) & Warm Cream (`#FFF8E7`) Design System** with subtle graph-paper background, Plus Jakarta Sans display typography, and responsive mobile-to-desktop layouts.
- **Authentication & Onboarding**: Argon2id hashing, JWT cookie/Bearer sessions, password reset flow, student/educator/admin RBAC, guided onboarding, JSON data export, and account deletion.
- **Diagnostic Assessments & Adaptive Quizzes**: Subject/topic diagnostics (MCQ, True/False, Fill in the Blank, Short Answer, Conceptual, Coding, Scenario) with hidden pre-submission answers, rubric grading, manual-review flagging, and rolling mastery adaptation.
- **Explainable Performance Analyzer & Recharts Analytics**: Subject mastery bar chart, score trend line, topic status donut chart, repeated-mistake tracking, and factual insights derived strictly from recorded assessments.
- **Hybrid Recommendation Engine**: Weighted heuristic ranking (knowledge gap 30%, prerequisite importance 25%, learning goal relevance 20%, difficulty fit 15%, format & language 10%) with transparent score breakdowns.
- **Live Educational Resource Discovery**: Queries OpenAlex, arXiv, Wikipedia, and Open Library APIs (plus optional Tavily/Serper/Brave web search) alongside curated official documentation (`docs.python.org`, `developer.mozilla.org`, `scikit-learn.org`, `postgresql.org`, `ocw.mit.edu`, `openstax.org`, `khanacademy.org`, `freecodecamp.org`, `fastapi.tiangolo.com`), with SSRF guards, robots.txt respect, and honest verification statuses.
- **Document-Grounded AI Tutor & RAG**: Upload PDF, DOCX, PPTX, CSV, or TXT files. Supports 6 tutoring modes (Simple, Step-by-Step, Practice, Socratic, Revision, Code) with page/section citations and prompt-injection filtering.
- **Personalized Learning Path Generator & Study Planner**: Topological prerequisite ordering, weak-topic prioritization, realistic daily study caps, editable roadmap tasks, and manual rescheduling.
- **Spaced-Repetition Revision (SM-2)**: Auto-generates flashcards and review schedules from missed/recalled assessment questions.
- **Syllabus Import**: Upload PDF/DOCX/TXT syllabi, review & edit extracted modules/topics, and save them as a personal course.
- **Privacy-First Admin & Educator Panel**: Aggregate usage metrics, system health, user activation toggle, resource management, and ingestion error logs—without exposing private student tutor conversations or uploads.

---

## Directory Structure

```text
learnpath-ai/
├── frontend/
│   ├── app/
│   │   ├── (auth)/          # login, register, forgot-password
│   │   ├── (dashboard)/     # dashboard, assessment, tutor, quizzes, resources,
│   │   │                    # learning-path, revision, schedule, analytics,
│   │   │                    # subjects, documents, notifications, settings, admin
│   │   ├── onboarding/
│   │   ├── globals.css
│   │   ├── layout.tsx
│   │   └── page.tsx         # landing page
│   ├── components/          # layout/ (Logo, Navbar, Footer, AppShell) & ui/
│   ├── hooks/               # useAuth, useToast
│   ├── lib/                 # api client, utils
│   ├── types/
│   └── tests/               # Vitest unit & component tests
├── backend/
│   ├── app/
│   │   ├── api/             # FastAPI routers
│   │   ├── core/            # config, security, rate_limit, ssrf, cache
│   │   ├── database/        # base, session, seed catalog
│   │   ├── models/          # SQLAlchemy ORM models
│   │   ├── schemas/         # Pydantic v2 schemas
│   │   ├── services/        # ai, rag, tutor, quiz, performance, recommendations,
│   │   │                    # learning_path, resource_discovery, document_parser,
│   │   │                    # revision, notifications
│   │   └── utils/           # sanitization, pagination
│   ├── migrations/          # Alembic + pgvector_setup.sql
│   ├── tests/               # pytest API & E2E workflow suite
│   ├── requirements.txt
│   └── requirements-optional.txt
├── docs/architecture.md
├── scripts/dev.ps1
├── docker-compose.yml
└── .env.example
```

---

## Quick Start (Local Development)

### 1. Environment Variables
Copy `.env.example` to `.env` (optional for local SQLite + no-LLM fallback mode).

Optional API credentials:
- `LLM_PROVIDER` (`openai` | `gemini` | `ollama` | `openai_compatible` | `none`) + `LLM_API_KEY` + `LLM_MODEL`
- `SEARCH_PROVIDER` (`tavily` | `serper` | `brave` | `none`) + `SEARCH_API_KEY`
- `DATABASE_URL` (defaults to `sqlite:///./learnpath.db`; set PostgreSQL URL for production)
- `REDIS_URL` (optional; falls back to in-memory cache/rate limiter)
- `ADMIN_EMAIL` / `ADMIN_PASSWORD` (optional bootstrap admin account)

### 2. Backend Setup (FastAPI)
```powershell
cd backend
uv venv --python 3.13 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
# Run Alembic migrations (optional; app lifespan also creates schema & seeds catalog)
.\.venv\Scripts\alembic.exe upgrade head
# Start API server
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
OpenAPI docs: `http://localhost:8000/docs`

### 3. Frontend Setup (Next.js)
```powershell
cd frontend
npm install
npm run dev
```
App URL: `http://localhost:3000`

### 4. Production Stack (Docker Compose: PostgreSQL + pgvector + Redis)
```bash
cp .env.example .env
# Edit .env with strong SECRET_KEY and POSTGRES_PASSWORD
docker compose up --build
# Enable pgvector HNSW column & index on PostgreSQL:
psql "$DATABASE_URL" -f backend/migrations/pgvector_setup.sql
```

---

## Running Tests

```powershell
# Backend (pytest)
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend (TypeScript + Vitest + production build)
cd frontend
npm run typecheck
npm test
npm run build
```

---

## Known Limitations & Notes

- **LLM Fallback Mode**: Without `LLM_API_KEY`, the AI Tutor synthesizes structured, citation-grounded answers locally using uploaded chunks and curriculum notes, and quiz generation draws from the curated question bank + objective/document templates.
- **Embeddings**: Uses deterministic 384-d hashed word+char TF-IDF embeddings by default (zero download required). Install `requirements-optional.txt` to enable local `sentence-transformers` and `pymupdf`.
- **PostgreSQL + pgvector & Redis**: Full Docker Compose configuration and `pgvector_setup.sql` are provided; local development defaults to SQLite JSON embeddings and in-memory caching when Postgres/Redis are unavailable.
- **Password Reset Email**: No SMTP server is bundled locally; non-production mode returns `dev_reset_token` directly in the API response so the reset flow can be exercised end-to-end.
- **Playwright**: Not bundled in core `requirements.txt`; add via `requirements-optional.txt` only when JS-rendered scraping is needed and permitted by `robots.txt`.
