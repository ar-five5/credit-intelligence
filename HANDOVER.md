# HANDOVER.md — State Continuity

> Internal build-process record, not current documentation. See [`README.md`](README.md#repository-guide).

_Update this after every major milestone. Attach CLAUDE.md + SPEC.md + HANDOVER.md when opening
a fresh chat session to reset token cost._

## Current status - 2026-08-20 (authoritative)
- Refreshed `generate_synthetic.py` to produce 10,000 applicants with an observed default rate of
  18.11%; the existing region-correlated proxy pattern remains and `region` remains excluded from
  model features.
- Retrained `v1`: AUC=0.891, accuracy=0.867, baseline approval disparate-impact ratio=0.898
  (passes the four-fifths rule). Retrained `v1-mitigated`: AUC=0.872, accuracy=0.861, ratio=0.991.
- Current verification: `63 passed, 1 skipped` in the full backend suite. The skipped test requires
  an explicitly configured live database URL.
- Compliance now exposes `/compliance/regional-metrics`; the dashboard renders approval, accuracy,
  default-recall, and false-rejection columns with their cutoff notes.
- Updated `seed.py` to backdate the full 10,000-applicant population when the database is seeded.
- Added DB-backed `/health`, generator/proxy/exclusion tests, README design decisions, and the
  factual `notes/` vault.

> The milestone sections below preserve earlier snapshots for continuity. Any older applicant
> counts, model metrics, disparate-impact ratios, and test counts are historical and superseded by
> this 2026-08-20 status.

## Historical progress (P3 complete; superseded by 2026-08-20 refresh)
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

## Historical progress (P4 complete; superseded by 2026-08-20 refresh)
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

## Historical progress (P5 complete; superseded by 2026-08-20 refresh)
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

## Historical progress (P6 in progress; superseded by 2026-08-20 refresh)
- `app/data/policy_documents.py` (8 synthetic policy chunks), `services/embeddings.py` (fastembed,
  **verified for real** — downloads BAAI/bge-small-en-v1.5 on first use, ~33s, then cached;
  produces 384-d vectors), `services/vector_store.py` (cosine similarity over `PolicyDoc` rows,
  pg_cosine design), `services/claude_client.py` (grounded system prompt + guardrails).

## Known blocks
- **`ANTHROPIC_API_KEY` in this shell is not a usable Anthropic API key** — real smoke-test call
  to `claude_client.generate_grounded_answer()` got `401 authentication_error: API key is
  invalid`. This env var is very likely Claude Code's own internal session credential, not a
  standalone key. The request itself was well-formed (clean 401 from the API, not a crash), so
  `claude_client.py`'s plumbing is correct — it just needs a **real key from
  console.anthropic.com** in `backend/.env` (`ANTHROPIC_API_KEY=sk-ant-...`) for the assistant
  to actually answer at demo time. Not blocking further coding — building the assistant router
  and tests with the Claude call mocked in the meantime.

## Historical progress (P6 complete; superseded by 2026-08-20 refresh)
- `routers/assistant.py` (`POST /assistant/query`) wired into main.py. 55 tests passing total —
  added vector_store ranking tests, real fastembed semantic-similarity tests (query embeds closer
  to a related sentence than an unrelated one — genuine integration test, not mocked), and API
  tests with `embed_text`/`generate_grounded_answer` monkeypatched (no repeated real Claude spend
  in the suite; the no-context guardrail path is exercised for real since it short-circuits
  before calling Claude at all).

## Historical progress (P8 complete; superseded by 2026-08-20 refresh)
- README.md, docs/architecture.md (ASCII diagram + AWS mapping/runbook), docs/demo-script.md
  (timed recording script), docs/PPT-outline.md (slide-by-slide, tied to live numbers not
  invented ones) all written.
- Closed a real spec gap found on review: SPEC.md's acceptance criteria wanted a drift-*over-time*
  chart; only the snapshot bar chart was wired to the frontend even though the backend
  timeseries endpoint already existed and was tested. Added a feature-selectable line chart to
  CompliancePage.jsx — verified against the live server (correct response shape, build clean).
- Fixed two doc/reality drifts in CLAUDE.md caught on review: `drift.py`'s actual location
  (`services/`, not `ml/`), and the real seeded usernames (`officer1` not `officer`, etc. — the
  original P0 doc was written before P4's auth design settled on the "1" suffix).
- **Everything left is P9 and needs the user**: real Postgres credentials + `python -m
  app.data.seed` against them, a real `ANTHROPIC_API_KEY`, the roll number for file naming, and
  someone to actually record the screen (no browser tool available here). Code/docs/tests are
  done; nothing else is blocked on more building.

## Historical progress (P7 complete; superseded by 2026-08-20 refresh)
- React frontend built and wired to every backend endpoint: LoginPage, AssessPage (applicant
  picker + manual entry, ShapWaterfall chart, NL summary), AuditPage (search, detail modal,
  re-explain, verify-chain), CompliancePage (approval/accuracy by region, disparate-impact,
  mitigation comparison, drift), AssistantPage (grounded chat). Role-gated nav + routes,
  SyntheticBanner throughout.
- **Verified end-to-end over real HTTP**, not just component code review: ran the actual backend
  (SQLite-backed, fully seeded — `backend/demo_dryrun.db`, gitignored) + `npm run dev`, then
  curl-tested every endpoint the UI calls (CORS preflight, login, applicants, score, audit
  list/detail/verify-chain/re-explain, compliance role-gating, assistant). All response shapes
  match what the components expect exactly. `npm run build` succeeds (713 modules, no errors).
- **No browser-automation tool is available in this environment** — could not literally click
  through the rendered UI. Both servers are left running right now
  (backend :8000, frontend http://localhost:5173) so the user can open it and look themselves;
  login as `officer1/Officer@123`, `compliance1/Compliance@123`, or `admin1/Admin@123`.
- **Bug found and fixed during this check**: an unhandled Claude API error was leaking as a raw
  500 text/plain response instead of clean JSON — routers/assistant.py now catches
  `anthropic.APIError` and returns a proper 502 with a detail message. 60 backend tests passing.

## Historical progress (P2 complete; superseded by 2026-08-20 refresh)
- `app/data/seed.py` written and **dry-run verified twice against throwaway SQLite files**
  (couldn't test against real Postgres yet — no credentials). Idempotent: seeds 3 demo users,
  1000 synthetic applicants, 8 embedded policy docs, syncs model_versions from disk, and — the
  important part — backdates **all 1000** applicants as simulated historical audit records
  spread across the last 90 days (~22s to run). Deliberately seeds the FULL population, not a
  sample: an earlier attempt at a 300/600-record sample introduced sampling noise on the
  disparate-impact ratio (0.82 and 0.81 vs. the true 0.767) that would have been confusing to
  reconcile against `bias.mitigation_comparison()`'s full-population number on the dashboard.
  Verified post-seed: hash chain valid, disparate impact ratio = 0.7674 (matches the
  population-level figure exactly, fails 4/5ths as expected), drift stable (max PSI 0.053, all
  features — expected, since it's sampled from the same population as the training baseline).
- Backend (P1-P6) is now functionally complete and fully tested against SQLite (55 tests). Only
  remaining backend work is running `seed.py` for real once Postgres credentials arrive.

## Next task
P7 — React frontend (Vite): AuthContext + api client, LoginPage, AssessPage (applicant picker +
manual entry, SHAP waterfall via recharts, NL summary), AuditPage (search/detail/re-explain/
verify-chain), CompliancePage (approval/accuracy-by-group, disparate impact, mitigation
comparison, drift charts), AssistantPage (policy chat), global SyntheticBanner + role-gated Nav.

## Known blocks (unchanged)
- Postgres credentials still needed for the actual dev-run/demo (see prior entry) — not blocking
  continued coding, SQLite covers all testing.
- Real `ANTHROPIC_API_KEY` still needed for the assistant to answer at demo time (see prior entry).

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
