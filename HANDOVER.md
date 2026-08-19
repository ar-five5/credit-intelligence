# HANDOVER.md — State Continuity

_Update this after every major milestone. Attach CLAUDE.md + SPEC.md + HANDOVER.md when opening
a fresh chat session to reset token cost._

## Current progress (as of P3 complete)
- Project scaffolded (backend/ + frontend/ folder tree, docs/). Git repo initialized, 1 commit (P0).
- Docs written: CLAUDE.md, SPEC.md, BUGS.md, this file, .gitignore, .env.example, docs/data-schema.md.
- **Backend skeleton (P1, code done; DB creation still blocked)**: config.py, db.py, models.py
  (all 5 ORM tables), schemas.py, auth.py (JWT+bcrypt utils), deps.py (get_current_user,
  require_role), main.py + `/health`. Verified: all deps installed cleanly in `backend/.venv`
  (including shap 0.52.0 — no fallback needed), `/health` returns 200 via TestClient.
- **Synthetic data (P2, generator done; seed.py not started)**: `generate_synthetic.py` produces
  1000 applicants. Deliberately tuned so region correlates with two infra-sensitive proxy features
  (utility_bill_timeliness, device_app_tenure_months) while true creditworthiness stays balanced
  (~0.53–0.60) across regions — proxy discrimination, not real risk difference.
- **ML core (P3, complete)**: features.py, train.py, model_registry.py, explainer.py (SHAP,
  verified additive to ~1e-10 in probability/risk space), scorer.py, nl_summary.py (deterministic
  template, no LLM). 17 unit tests passing (`pytest -q`). Trained model_v1: AUC=0.859,
  accuracy=0.776. **Disparate impact ratio (approval rate, min/max by region) = 0.767 — fails the
  4/5ths rule**, a clean demo story for the compliance dashboard + bias-mitigation toggle.

## Current progress (as of P4 complete)
- **P4 done**: `services/audit_logger.py` (append-only hash chain, sha256, genesis + link
  verification, `verify_chain()`), `routers/auth_routes.py` (`POST /auth/login`),
  `routers/score.py` (`POST /score`, supports both `applicant_id` lookup and manual `features`
  entry, always writes an audit record). Wired into `main.py`. Fixed a real portability bug along
  the way: `PolicyDoc.embedding` was `ARRAY(Float)` (Postgres-only, breaks SQLite `create_all`) —
  changed to `JSON` (matches the pg_cosine design anyway). Also changed `AuditRecord.created_at`
  from `DateTime` to a `String` ISO-8601 column so the hashed string round-trips exactly on
  read (a native DateTime column reformats on re-fetch across SQLite/Postgres, which would cause
  false-positive tamper detection on legitimate records).
- Test infra: `tests/conftest.py` provides `db_session` (in-memory SQLite via StaticPool) and
  `client` (FastAPI TestClient with `get_db` overridden + 3 seeded demo users). This lets
  development continue fully tested without the real Postgres connection.
- 29 unit/API tests passing (`pytest -q`).

## Current progress (as of P5 complete)
- **P5 done**: `routers/audit.py` (list/search, detail, `POST /{id}/re-explain` — reproduces a
  past decision from the STORED model_version + feature_values, proves it matches the stored
  SHAP/risk_score exactly; `GET /verify-chain`). `services/bias.py` (live approval-rate-by-group
  from the audit log, accuracy-by-group from the model's held-out test metrics, disparate-impact
  4/5ths-rule ratio, `mitigation_comparison()` re-scoring the full synthetic population with
  baseline vs. mitigated model). `services/drift.py` (PSI snapshot + time-series bucketing).
  `routers/compliance.py` (all endpoints role-gated to compliance/admin via `require_role`).
- **Real bias-mitigation story, verified**: `train.py` now also trains `v1-mitigated` (drops
  `utility_bill_timeliness` + `device_app_tenure_months`, the two infra-suppressed proxies,
  `is_active=False` so it's never used for live scoring). Baseline v1 disparate-impact ratio =
  **0.767 (fails 4/5ths rule)**; v1-mitigated = **0.875 (passes)** — a real, reproducible
  before/after for the compliance dashboard, not a hardcoded number.
- 47 tests passing (`pytest -q`).
- Backend feature set is now functionally complete except the RAG assistant (P6) and the actual
  Postgres wiring (tables created + seed.py run) — both blocked/pending, see below.

## Next task
P6 — RAG credit-policy assistant: `services/vector_store.py` (interface + numpy-cosine-over-
Postgres impl per the locked pg_cosine decision), `services/embeddings.py` (fastembed),
`services/claude_client.py` (grounded system prompt + guardrails), `routers/assistant.py`
(`POST /assistant/query`). Keep fully isolated from the scoring path. Can continue building/
testing against SQLite in the meantime.

## Known blocks
- **Postgres credentials needed** for the actual dev run / demo (not for continued coding — using
  SQLite for unit tests in the meantime). Asked user for either (a) the postgres superuser
  password so I create a `ps2_app` role + `ps2_credit` DB myself, or (b) they run 2 psql lines
  themselves and give me just the new `ps2_app` password. **Awaiting reply.**
- **Roll number** placeholder — needed only at final packaging (P9).
- Docker daemon not reachable; pgvector not installed — by design, using `VECTOR_BACKEND=pg_cosine`
  (see CLAUDE.md). Not a blocker, just documented as a deliberate substitution.

## Resolved
- ~~shap on Python 3.13 wheel risk~~ — shap 0.52.0 installed and imports cleanly; SHAP-in-probability-
  space additivity verified experimentally before writing explainer.py (see git log P3 commit).

## Token protocol
Every 3–4 prompts, update this file, then consider opening a new chat session attaching
CLAUDE.md + SPEC.md + HANDOVER.md instead of relying on growing chat history.
