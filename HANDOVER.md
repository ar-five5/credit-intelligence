# HANDOVER.md — State Continuity

_Update this after every major milestone. Attach CLAUDE.md + SPEC.md + HANDOVER.md when opening
a fresh chat session to reset token cost._

## Current progress (as of P0)
- Project scaffolded (backend/ + frontend/ folder tree, docs/).
- Docs written: CLAUDE.md, SPEC.md, BUGS.md, this file, .gitignore, .env.example.
- `docs/data-schema.md` drafted (data model artifact).
- Git repo not yet initialized. No backend/frontend code written yet.

## Next task
P1 — Backend skeleton: `config.py`, `db.py`, `models.py` (SQLAlchemy ORM per data-schema.md),
`schemas.py`, `main.py` + `/health`. Then create the `ps2_credit` database and tables against
the local PostgreSQL 16 instance (`localhost:5432`).

## Known blocks
- **Postgres password needed**: native PG16 is running (service `postgresql-x64-16`, port 5432
  listening) but the superuser password set at install time is only known to the user. Needed to
  write `backend/.env` `DATABASE_URL` and to create the `ps2_credit` DB (or a dedicated
  `ps2_app` role).
- **shap on Python 3.13**: unverified whether `shap` has prebuilt wheels for 3.13 on Windows yet.
  Contingency documented in the plan (3.11 venv fallback, or linear-model coefficient fallback).
- **Roll number** placeholder — needed only at final packaging (P9).
- Docker daemon not reachable; pgvector not installed — by design, using `VECTOR_BACKEND=pg_cosine`
  (see CLAUDE.md). Not a blocker, just documented as a deliberate substitution.

## Token protocol
Every 3–4 prompts, update this file, then consider opening a new chat session attaching
CLAUDE.md + SPEC.md + HANDOVER.md instead of relying on growing chat history.
