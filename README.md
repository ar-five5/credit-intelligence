# PS2 — AI-Powered Financial Inclusion: Dynamic Risk Assessment

> ⚠ **All data in this project is synthetically generated.** No real applicants, no real
> personal data, no real lending policy. See [Synthetic data](#synthetic-data) below.

Evaluates creditworthiness for unbanked/underserved applicants using alternative-data signals
(mobile recharge behavior, utility bill timeliness, UPI activity, rent payment consistency,
device/app tenure) instead of traditional credit bureau history — with SHAP-based
explainability, an immutable hash-chained audit trail, and a compliance dashboard that measures
and mitigates proxy discrimination against a protected attribute (region).

Full architecture: [`docs/architecture.md`](docs/architecture.md). Data model:
[`docs/data-schema.md`](docs/data-schema.md). Build state / history:
[`HANDOVER.md`](HANDOVER.md).

## Tech stack

- **Frontend**: React 18 + Vite, react-router-dom, axios, recharts
- **Backend**: Python 3.13, FastAPI, SQLAlchemy 2, scikit-learn, **shap**, fastembed, Anthropic SDK
- **Database**: PostgreSQL (native local install, or RDS in the AWS mapping)
- **Vector search**: embeddings stored in Postgres, cosine similarity computed in Python
  (`VECTOR_BACKEND=pg_cosine`) — see [Why not literal pgvector?](#why-not-literal-pgvector)
- **AI**: Anthropic Claude — used only by the isolated credit-policy assistant, never for scoring
  or explainability (those come from SHAP only; see `CLAUDE.md` guardrails)

## Prerequisites

- Python 3.13+, Node 18+, a running PostgreSQL instance (local install or RDS)
- An Anthropic API key (only required for the policy assistant to answer — everything else
  works without one)

## Setup

### 1. Database

Create a dedicated low-privilege role and database (run in `psql` as a superuser — this keeps
the superuser password out of `.env` entirely):

```sql
CREATE ROLE ps2_app WITH LOGIN PASSWORD 'choose-a-password';
CREATE DATABASE ps2_credit OWNER ps2_app;
```

### 2. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows; use `source .venv/bin/activate` on macOS/Linux
pip install -r requirements.txt

copy ..\.env.example .env       # Windows; `cp ../.env.example .env` elsewhere
# Edit backend/.env:
#   DATABASE_URL=postgresql+psycopg://ps2_app:<password>@localhost:5432/ps2_credit
#   JWT_SECRET=<any long random string>
#   ANTHROPIC_API_KEY=<your key>   (optional — only the policy assistant needs it)

python -m app.data.generate_synthetic   # writes backend/app/data/synthetic_applicants.csv
python -m app.ml.train                  # trains model_v1 + the bias-mitigation comparison variant
python -m app.data.seed                 # creates tables, seeds users/applicants/policy docs/audit history

uvicorn app.main:app --reload --port 8000
```

Backend is now at `http://localhost:8000` (interactive API docs at `/docs`).

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend is now at `http://localhost:5173`.

### 4. Demo accounts (seeded, synthetic)

| Username | Password | Role |
|---|---|---|
| `officer1` | `Officer@123` | officer — Assess, Audit, Assistant |
| `compliance1` | `Compliance@123` | compliance — adds Compliance dashboard |
| `admin1` | `Admin@123` | admin — full access |

### 5. Tests

```bash
cd backend
pytest -q
```

Tests run against an in-memory SQLite database (no Postgres connection needed to run the suite),
but do require `python -m app.ml.train` to have been run first (several tests read the trained
model's metadata).

## Environment variables

See [`.env.example`](.env.example) for the full list with placeholders. Never commit a real
`.env` — both `backend/.env` and `frontend/.env` are gitignored.

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLAlchemy connection string (Postgres in normal use; tests use SQLite) |
| `JWT_SECRET` | Signs auth tokens — any long random string, generate a real one for real use |
| `ANTHROPIC_API_KEY` | Claude API key for the policy assistant only |
| `VECTOR_BACKEND` | `pg_cosine` (default) or `pgvector` if the extension is available |
| `CORS_ORIGINS` | Comma-separated origins allowed to call the API (defaults to the Vite dev server) |

## Design Decisions

- **Schema**: The application keeps its existing five-table PostgreSQL schema: `users`,
  `applicants`, `audit_records`, `model_versions`, and `policy_docs`. Alternative-data features
  are stored on `applicants` because the ML pipeline, audit trail, seed process, and API already
  depend on that contract.
- **Region exclusion**: `region` is retained as a synthetic protected attribute for fairness
  measurement, but it is excluded from `app.ml.features.FEATURE_COLUMNS` and every scoring model.
- **Default rate**: The seeded label threshold produces an approximately 18% synthetic default
  rate, keeping the lending portfolio realistic while retaining enough defaults for evaluation.
- **Model and explanations**: The active model is a versioned gradient-boosting classifier. Risk
  explanations are rendered from SHAP contributions; Claude is isolated to the policy assistant.
- **Fairness and mitigation**: The compliance dashboard reports approval rates, accuracy by
  region, the four-fifths disparate-impact ratio, and a comparison model that drops the two
  region-correlated proxy features.
- **Audit and drift**: Assessments are append-only, SHA-256 hash-chained records. PSI compares
  audit-log feature distributions with the active model's training baseline.

## Synthetic data

Every applicant, transaction signal, and audit record in this system is generated by
`backend/app/data/generate_synthetic.py` — a Python script, not real data. The UI displays a
persistent banner reminding of this. Region (`north`/`south`/`east`/`west`) is a synthetic
protected attribute deliberately correlated with two alternative-data features (utility bill
timeliness, device/app tenure) to model real infrastructure-access disparities, **not** any
actual difference in creditworthiness — this is what lets the compliance dashboard demonstrate
and measure proxy discrimination. See `docs/data-schema.md` for the exact generative design.

## Why not literal pgvector?

The spec allows "pgvector or equivalent." This machine's native Windows PostgreSQL install
doesn't ship the pgvector extension, and building it requires an MSVC toolchain. Rather than
block on that, embeddings are stored as plain JSON in Postgres and semantic search is computed
with cosine similarity in Python (`services/vector_store.py`) — instant at this corpus size (a
handful of policy documents) and fully portable. Setting `VECTOR_BACKEND=pgvector` once the
extension is available is a one-line config change; the `vector_store.py` interface doesn't
change for callers.

## AWS deployment

Not deployed for the submission deadline — see [`docs/architecture.md`](docs/architecture.md)
for the full target mapping (EC2/Lambda, RDS, S3/CloudFront, Secrets Manager) and a deploy
runbook. The app is already `.env`-driven with no hardcoded infrastructure assumptions, so this
is a follow-up step, not a rewrite.

## Responsible AI notes

- **Explainability is SHAP, never an LLM.** The risk score's contribution breakdown (chart and
  natural-language summary) is derived directly from `shap.TreeExplainer` output. Claude is only
  used for the separate policy-assistant chat and cannot see or influence a risk decision.
- **Every assessment is immutably audited**: timestamp, applicant ID, full input feature values,
  model version, risk score, decision, and SHAP vector, hash-chained so tampering is detectable
  (`GET /audit/verify-chain`).
- **Bias is measured, not assumed.** The compliance dashboard computes a live disparate-impact
  ratio from actual assessments and a full-population before/after comparison against a
  mitigated feature set — both are real numbers computed from the model, not hardcoded.
