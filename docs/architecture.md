# Architecture

All data flowing through this system is synthetic. See `README.md` → Synthetic data.

## System diagram

```
                              ┌──────────────────────────────┐
                              │   React (Vite) SPA  :5173     │
                              │  "SYNTHETIC DATA" banner       │
                              │  Login · Assess · Audit ·      │
                              │  Compliance · Assistant        │
                              └───────────────┬────────────────┘
                                              │ JWT Bearer (axios)
                                              ▼
                              ┌──────────────────────────────┐
                              │   FastAPI REST  :8000          │
                              │   (uvicorn, CORS-restricted)   │
                              └───────────────┬────────────────┘
                                              │
        ┌───────────────┬─────────────────────┼─────────────────────┬───────────────┐
        ▼               ▼                     ▼                     ▼               ▼
   /auth/login     /score                 /audit/*             /compliance/*    /assistant/*
   (JWT + bcrypt)  (integrity-critical)   (read-only over       (role-gated:     (isolated RAG
                        │                  the audit trail)      compliance/     path)
                        │                                        admin)              │
                        ▼                                             │              ▼
        ┌───────────────────────────────┐                            │    ┌──────────────────────┐
        │ SHAP scoring path              │                            │    │ embed_text (fastembed)│
        │  features -> model(vN)         │                            │    │  -> cosine similarity  │
        │  -> risk_score -> SHAP         │                            │    │     over policy_docs   │
        │  -> deterministic NL summary   │                            │    │  -> Claude (grounded,   │
        │  (never an LLM)                │                            │    │     guarded, cited)     │
        └───────────────┬────────────────┘                            │    └───────────┬────────────┘
                        │ append-only, hash-chained                   │                │
                        ▼                                             │                │
        ┌───────────────────────────────┐                            │                │
        │ audit_records                  │◄───────────────────────────┘                │
        │ (sha256 chain, tamper-evident)  │                                             │
        └───────────────┬────────────────┘                                             │
                        │                                                              │
                        ▼                                                              ▼
        ┌───────────────────────────────────────────────────────────────────────────────┐
        │                    PostgreSQL  (ps2_credit)                                    │
        │  users · applicants · audit_records · model_versions · policy_docs(embedding)  │
        └───────────────────────────────────────────────────────────────────────────────┘

        ┌───────────────────────────────┐
        │ models_store/ (disk)           │  model_v1.joblib + .meta.json (feature_list,
        │ versioned artifacts             │  metrics, drift_baseline) — synced into
        │                                 │  model_versions on seed/startup
        └───────────────────────────────┘
```

## Component notes

**Frontend (React + Vite).** Role-gated routing (officer / compliance / admin), JWT stored in
`localStorage`, axios interceptor attaches the bearer token. `ShapWaterfall.jsx` renders the
*exact* SHAP contribution vector returned by `/score` — the chart and the natural-language
summary can never disagree because both are derived from the same numbers server-side.

**FastAPI backend.** Routers: `auth_routes`, `score`, `audit`, `compliance`, `assistant`,
`applicants`, `model`. Pydantic v2 validates every input (range-constrained alt-data features).
CORS restricted to the configured frontend origin. All external-service calls (Claude, the
embedding model) are caught at the router boundary and translated to clean `502` responses
instead of leaking raw framework errors — found and fixed via manual integration testing.

**SHAP scoring path (integrity-critical).** `ml/scorer.py` loads the *active* versioned model,
runs prediction, and calls `ml/explainer.py` (`shap.TreeExplainer`, `model_output="probability"`,
interventional perturbation over a cached background sample) — verified experimentally that
`base_value + Σcontributions == risk_score` to ~1e-10. `services/nl_summary.py` renders that
same vector as text via a deterministic template; it never calls an LLM.

**Audit pipeline.** `services/audit_logger.py` is the *only* write path to `audit_records`: no
update/delete function exists in the module. Each record is sha256-hashed over its canonical
JSON payload plus the previous record's hash (genesis = 64 zeros), forming a tamper-evident
chain. `GET /audit/verify-chain` walks and recomputes; `POST /audit/{id}/re-explain` reproduces
a past decision from its *stored* `model_version` and inputs — this is the literal answer to
"justify a decision you made months ago," even after the model has since been retrained.

**Model versioning.** `ml/train.py` writes a versioned artifact (`model_v{N}.joblib`) plus a
`.meta.json` (feature list, held-out test metrics incl. accuracy-by-group, PSI drift baseline)
to `models_store/`. `ml/model_registry.py` reads these; `data/seed.py` mirrors them into the
`model_versions` table. Every score and audit record is stamped with the version that produced
it, so retraining never breaks reproducibility of past decisions.

**Compliance dashboard.** `services/bias.py` computes a *live* approval-rate-by-group from the
actual audit trail, accuracy-by-group from the model's held-out test evaluation (live accuracy
isn't computable for declined applicants in production — the reject-inference problem — so this
uses the standard held-out-set convention), the disparate-impact ("4/5ths rule") ratio, and a
full-population before/after comparison against a mitigated model variant that drops the two
infra-sensitive proxy features. `services/drift.py` computes Population Stability Index against
each feature's training-time baseline, both as a current snapshot and bucketed over time.

**Policy assistant (isolated RAG).** `data/policy_documents.py` holds 8 synthetic policy
chunks. `services/embeddings.py` (fastembed, local ONNX, no API key) embeds them at seed time;
`services/vector_store.py` does cosine-similarity retrieval (`VECTOR_BACKEND=pg_cosine`, see
README); `services/claude_client.py` answers strictly from the retrieved context with a system
prompt that refuses to answer outside it and never issues lending decisions. This path shares no
code with the scoring path — Claude cannot influence a risk score or its explanation.

## AWS deployment mapping (documented; not deployed for the submission deadline)

| Component | Local (this repo) | AWS target |
|---|---|---|
| Frontend | Vite dev server | Static build (`npm run build`) → S3 + CloudFront |
| Backend | `uvicorn` process | EC2 (small instance, systemd-managed) or Lambda + API Gateway (via Mangum) |
| Database | Native PostgreSQL | RDS for PostgreSQL (pgvector extension available on RDS, unlike this dev machine) |
| Model artifacts | `backend/app/models_store/` on disk | EBS volume (EC2) or bundled into the Lambda package / S3 + cold-load |
| Secrets | `backend/.env` (gitignored) | AWS Secrets Manager or SSM Parameter Store, injected as env vars |
| Vector search | Python cosine over Postgres JSON | Current code path remains Python cosine; a separate pgvector backend could be added behind the same caller boundary |

**Why not deployed now:** the submission is a recorded demo + code, not a live URL, so a real
AWS deploy buys nothing on the graded artifact while adding real time/cost/debugging risk two
days before the deadline. The app is already `.env`-driven and has no hardcoded infrastructure
assumptions, so this is a same-code follow-up, not a rewrite — a reasonable next step between
submission and the 24–25 Aug panel pitch if a live URL is wanted.

**Rough deploy runbook (for that follow-up):**
1. RDS: create a `db.t3.micro` PostgreSQL instance, run the same `CREATE ROLE` / seed sequence
   from the README against it.
2. EC2: small instance, clone the repo, same backend setup steps, run behind `systemd` +
   `nginx` (or swap to Lambda + Mangum for the FastAPI app if preferring serverless).
3. S3 + CloudFront: `npm run build` in `frontend/`, upload `dist/` to an S3 bucket, serve via
   CloudFront; set `VITE_API_BASE_URL` to the EC2/API Gateway URL before building.
4. Move `ANTHROPIC_API_KEY` and `JWT_SECRET` into Secrets Manager; reference them as env vars in
   the EC2 launch config or Lambda configuration instead of a committed `.env`.
