# BUGS.md — Error & Edge-Case Tracking

> Internal build-process record, not current documentation. See [`README.md`](README.md#repository-guide).

Log format (keep each entry short — max 3 lines of actual error output):

```
### [DATE] short-title
Error: <exact error message, max 3 lines>
Cause: <one line>
Fix: <one line, or "open">
```

---

## Log

### [2026-08-19] SQLAlchemy ARRAY type breaks on SQLite
Error: `sqlalchemy.exc.CompileError: (in table 'policy_docs', column 'embedding'): ... can't
render element of type ARRAY`
Cause: `ARRAY(Float)` is Postgres-only; SQLite DDL compiler can't render it, breaking `create_all()`.
Fix: changed `PolicyDoc.embedding` to `JSON` — portable, and matches the pg_cosine design anyway.

### [2026-08-19] Hash-chain false-positive tamper detection risk
Error: (caught before it manifested, via design review) `AuditRecord.created_at` as a native
`DateTime` column round-trips inexactly across SQLite/Postgres reads.
Cause: re-fetched datetime could reformat vs. the string that was originally hashed at insert time.
Fix: store `created_at` as ISO-8601 `String`, not `DateTime` — round-trips byte-for-byte.

### [2026-08-19] Assistant endpoint leaked raw 500 on Claude/embedding failure
Error: `HTTP/1.1 500 Internal Server Error` / `text/plain`, not JSON (found via live curl test
against an invalid ANTHROPIC_API_KEY).
Cause: `anthropic.APIError` and embedding-model network errors were unhandled in the router.
Fix: catch both in `routers/assistant.py`, return clean `502` JSON with an actionable detail.

### [2026-08-19] Sampling noise in seed.py's live disparate-impact ratio
Error: none (logic bug, not a crash) — a 300/600-record historical sample showed disparate
impact ratio 0.82/0.81 (passes 4/5ths), disagreeing with the full-population 0.767 (fails).
Cause: region-level approval rates on a partial sample carry enough statistical noise (~75-150
per region) to swing the ratio across the 0.8 threshold.
Fix: seed.py backdates the full 1000-applicant population instead of a sample — live dashboard
now matches the full-population bias audit exactly (0.7674).
