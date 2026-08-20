# CLAUDE.md — PS2 Credit Risk Assessment: Tech Stack & Guardrails

## Tech stack
- **Frontend**: React 18 + Vite, react-router-dom, axios, recharts. Port 5173.
- **Backend**: Python 3.13, FastAPI + uvicorn, SQLAlchemy 2 + psycopg (v3), pydantic v2 +
  pydantic-settings, PyJWT + bcrypt, scikit-learn, shap, numpy, pandas, joblib, fastembed,
  anthropic. Port 8000.
- **Database**: PostgreSQL 16, native Windows install, `localhost:5432`, db `ps2_credit`.
- **Vector search**: the current implementation stores JSON embeddings in Postgres and computes
  cosine similarity in Python (`VECTOR_BACKEND=pg_cosine`). The caller boundary is isolated so a
  pgvector backend could be added later; setting a config value alone does not switch implementations.
- **AI layer**: Anthropic Claude API — used ONLY for the isolated RAG credit-policy assistant.
  Never used to generate or alter risk explanations (those come from SHAP only).
- **Cloud**: AWS (EC2/Lambda + RDS + S3/CloudFront) — documented in `docs/architecture.md`,
  not deployed for the deadline. App is `.env`-driven and Dockerizable so deploy is a later step.

## Build / run commands

Backend:
```
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy ..\.env.example .env      # then fill in DATABASE_URL password, ANTHROPIC_API_KEY, JWT_SECRET
python -m app.data.generate_synthetic
python -m app.ml.train
python -m app.data.seed
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Do not bind the backend to `127.0.0.1`; the frontend cannot reach a loopback-only bind.

Frontend:
```
cd frontend
npm install
npm run dev
```

Tests:
```
cd backend
pytest -q
```

## Folder structure
```
backend/app/          main.py config.py db.py models.py schemas.py auth.py deps.py
backend/app/ml/        features.py train.py model_registry.py scorer.py explainer.py
backend/app/services/  audit_logger.py bias.py drift.py nl_summary.py embeddings.py vector_store.py claude_client.py
backend/app/routers/   auth_routes.py applicants.py score.py audit.py compliance.py assistant.py model.py
backend/app/data/      generate_synthetic.py seed.py policy_documents.py
backend/app/models_store/  model_v1.joblib  model_v1.meta.json (+ v1-mitigated, gitignored)
backend/tests/         test_*.py
frontend/src/          api/ auth/ components/ pages/ App.jsx main.jsx
docs/                   architecture.md data-schema.md demo-script.md PPT-outline.md
```

## Credit directive
Do not rewrite entire files. Output only modified lines or targeted patches (via Edit, not Write)
once a file exists, to save tokens and preserve unrelated code.

## Immutable guardrails
- **No hardcoded secrets.** All credentials (DB URL, JWT secret, Anthropic key) come from
  environment variables via `config.py` (pydantic-settings). `.env` is gitignored;
  `.env.example` documents required keys with placeholders only.
- **No deletion of auth config.** `auth.py`, `deps.py`, and role-gating on audit/compliance
  routes must not be removed or bypassed, even temporarily for debugging.
- **Short, modular functions.** One responsibility per function; prefer composition over long
  procedural blocks.
- **Model version stamped on every prediction.** `scorer.py` always reads the active version
  from `model_registry.py` and includes it in the response and the audit record.
- **Immutable audit records.** `audit_logger.py` only INSERTs, never UPDATEs/DELETEs
  `audit_records`. Each record is hash-chained to the previous one (`prev_hash` → `record_hash`).
- **Explainability is a SHAP rendering, not an LLM opinion.** `nl_summary.py` builds its text
  from the SHAP contribution vector via a deterministic template. It must never call an LLM.
  Claude is only used in `services/claude_client.py` for the isolated policy assistant.

## Code style
- Short function bodies (~5–25 lines); meaningful variable/function names.
- Tag business-logic functions with a leading comment matching their domain, e.g.:
  `#creditworthiness-eval`, `#alternative-data-aggregation`, `#bias-check`, `#audit-logger`,
  `#shap-explainer`, `#model-versioning`, `#feature-drift`.
- Avoid decorative or low-information comments (no `# ---`, no restating the function name).
- Every dataset, table, and UI screen touching applicant data must visibly say **SYNTHETIC DATA**.

## Demo users (synthetic, seeded)
`officer1 / Officer@123` · `compliance1 / Compliance@123` · `admin1 / Admin@123`
