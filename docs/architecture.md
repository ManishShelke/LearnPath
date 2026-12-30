# LearnPath AI — Architecture & API Guide

## High-Level Architecture

- **Frontend (`frontend/`)**: Next.js App Router (TypeScript, Tailwind CSS v4, Framer Motion, React Hook Form + Zod, Recharts). Design tokens replicate the Electric Blue (`#0047FF`) + Warm Cream (`#FFF8E7`) graph-paper aesthetic with Dark Navy (`#15213D`) typography.
- **Backend (`backend/`)**: FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic migrations. Portable across SQLite (local fallback) and PostgreSQL + pgvector (`migrations/pgvector_setup.sql`).
- **AI / ML / RAG Layer (`backend/app/services/`)**:
  - `ai/provider.py`: Configurable LLM adapter (`openai`, `gemini`, `ollama`, `openai_compatible`, or `none`).
  - `rag/embeddings.py`: Fixed 384-d vectors via local `sentence-transformers` (optional) or deterministic hashed word/character TF-IDF embeddings (zero external download needed).
  - `rag/retriever.py`: Page- and section-preserving chunker + hybrid dense/lexical retrieval with prompt-injection sanitization.
  - `document_parser/parser.py`: PDF (`pymupdf` or `pypdf`), DOCX (`python-docx`), PPTX (`python-pptx`), CSV, TXT extraction + magic-byte validation + flexible syllabus importer.
  - `performance/analyzer.py`: Configurable explainable mastery calculator distinguishing `diagnostic_estimate`, `developing`, and `confirmed` confidence. Never increments mastery on page views.
  - `recommendations/engine.py`: Hybrid scorer — Knowledge Gap (30%), Prerequisites (25%), Goals (20%), Difficulty Fit (15%), Format & Language (10%) — with natural-language explanations.
  - `resource_discovery/discovery.py`: Public academic APIs (OpenAlex, arXiv, Wikipedia, Open Library), optional Tavily/Serper/Brave web search API, robots.txt-respecting & SSRF-protected HTML extractor, deduplication, and `IngestionLog`.
  - `tutor/service.py`: 6 modes (`simple`, `step_by_step`, `practice`, `socratic`, `revision`, `code`) with citation badges and clear separation of document-grounded vs general knowledge.
  - `quiz/engine.py`: Adaptive difficulty engine (rolling mastery history), 7 question types, hidden answers pre-submission, rubric-based grading with `needs_manual_review`.
  - `learning_path/generator.py`: Topological prerequisite ordering, weak-topic prioritization, realistic daily study caps.
  - `revision/scheduler.py`: Configurable SM-2 spaced-repetition scheduler.

## Security & Privacy Highlights

- Argon2id password hashing + HS256 JWT (HTTP-only `SameSite=Lax` cookie + Bearer header support).
- Strict `user_id` isolation across documents, assessments, mastery, learning paths, tasks, revision cards, tutor chats, notes, and notifications.
- Admin/Educator panel exposes aggregate counts, resource approval, and ingestion logs only — **never** private student tutor chats or uploaded files.
- SSRF guard blocks loopback, RFC1918 private ranges, link-local metadata endpoints, non-HTTP(S) schemes, and validates every redirect hop.
- HTML stripping via `nh3` and prompt-injection filtering on retrieved document excerpts.
- Full GDPR-style JSON export (`GET /api/auth/export`) and account/file deletion (`DELETE /api/auth/account`).

## Interactive OpenAPI Docs

When the backend is running on port 8000:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`
