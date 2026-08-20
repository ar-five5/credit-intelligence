# SPEC.md — MVP Scope & User Flows

> Internal build-process record, not current documentation. See [`README.md`](README.md#repository-guide).

## Problem statement summary
Evaluate creditworthiness for unbanked/underserved applicants using **synthetic alternative
data** (mobile recharge behavior, utility bill timeliness, UPI transaction activity, rent
payment consistency, device/app tenure) instead of traditional credit bureau history. The system
must be **regulator-defensible**: every decision is explainable (SHAP, not LLM opinion),
permanently and immutably logged with the exact model version and inputs used, and measurably
checked for bias against a protected attribute (region).

## Core user flow (MVP, 5 screens)
1. **Login** — pick a seeded role (loan officer / compliance officer / admin).
2. **Assess** — select a synthetic applicant (or hand-enter alt-data values) → submit →
   see risk score, decision (approve/review/decline), SHAP waterfall chart, and the matching
   SHAP-derived natural-language explanation.
3. **Audit Log** — searchable table of every past assessment → open one → see full stored
   inputs/SHAP/model version → "Re-explain" reproduces the same explanation from stored data →
   "Verify chain" confirms no record has been tampered with.
4. **Compliance Dashboard** — approval rate by region, model accuracy by region, disparate-impact
   ratio, feature drift (PSI) over time.
5. **Policy Assistant** — ask a free-text question about lending policy; Claude answers grounded
   in retrieved synthetic policy documents (RAG), with citations. Fully separate from scoring.

## Out of scope
- No custom OAuth/social login — hardcoded seeded users + JWT only.
- No real alternative-data API integrations (telco, UPI, utility providers) — synthetic only.
- No real bureau data, no real PII of any kind.
- No literal pgvector extension (native Windows PG doesn't ship it) — Postgres + Python cosine
  similarity behind a swappable interface stands in; documented as pgvector-equivalent.
- No live AWS deployment for submission — architecture documented, demo runs locally.
- No mobile responsiveness polish, no i18n, no password-reset flow, no email sending.
- No exhaustive edge-case validation — basic Pydantic range/type validation only.

## UI sketch
- **Login**: role dropdown/username + password, single submit button.
- **Assess**: left = form (applicant picker OR 7 alt-data sliders/inputs), right = result card
  (score gauge, decision badge, SHAP waterfall bar chart, NL summary paragraph).
- **Audit**: top = search box (applicant id / date range), table below (id, date, applicant,
  decision, model version), row click → detail drawer (full JSON-ish view + re-explain + verify
  buttons).
- **Compliance**: 4 chart cards in a grid — approval-by-region bar, accuracy-by-region bar,
  disparate-impact ratio indicator, drift-over-time line chart.
- **Assistant**: chat-style input + response list, each answer shows cited policy doc snippet(s).
- Persistent top banner: **"⚠ SYNTHETIC DATA — for hackathon demo only, not real applicants."**

## Acceptance criteria (demo must show)
- [ ] Alternative-data input (via picker or manual entry) accepted and validated.
- [ ] Risk assessment calculation returns score + decision + model version.
- [ ] SHAP-driven explainability: waterfall chart AND NL summary both derived from the same
      SHAP vector (never independently generated).
- [ ] Every assessment writes an immutable, hash-chained audit record; chain verifies as intact.
- [ ] A past decision can be pulled up by search and re-explained using stored SHAP + version.
- [ ] Compliance dashboard shows approval/accuracy by region + drift, computed from real seeded
      history (not hardcoded numbers).
- [ ] Bias is demonstrable: region correlates with outcomes in the synthetic data, and the
      dashboard/disparate-impact ratio makes this visible.
- [ ] Policy assistant answers are grounded in retrieved synthetic docs and cite sources.
- [ ] All synthetic data clearly labelled in UI, README, and code.
