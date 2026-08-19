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

## Next task
P4 — wire up `/score`, `/auth/login`, and `audit_logger.py` (hash-chained INSERT). Strategy: build
and unit-test these against an in-memory SQLite session (via `get_db` dependency override) so
progress continues without waiting on Postgres — only the final dev-run/demo needs the real
Postgres connection string.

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
