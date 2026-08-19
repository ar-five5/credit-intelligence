# Decisions

## Model algorithm
Choice: Versioned `GradientBoostingClassifier`; live model `v1` and comparison model `v1-mitigated` (`backend/app/ml/train.py`).
Why:
Alternative rejected:

## Fairness metric
Choice: Approval-rate disparate-impact ratio, calculated as the lowest regional approval rate divided by the highest, with the four-fifths threshold (`backend/app/services/bias.py`).
Why:
Alternative rejected:

## Feature selection
Choice: Seven alternative-data features from `FEATURE_COLUMNS`; the mitigated comparison drops utility timeliness and device/app tenure (`backend/app/ml/features.py`, `backend/app/ml/train.py`).
Why:
Alternative rejected:

## Exclusion of region
Choice: `region` is retained as a protected attribute for measurement and is excluded from all model feature lists (`backend/app/ml/features.py`).
Why:
Alternative rejected:

## Missing-value handling
Choice: No imputation is applied; scoring requires every feature and validates its numeric range (`backend/app/ml/features.py`).
Why:
Alternative rejected:

## Synthetic data approach
Choice: Seeded NumPy generation with 10,000 synthetic applicants, region-correlated proxy features, and region-independent labels (`backend/app/data/generate_synthetic.py`).
Why:
Alternative rejected:

## LLM role in explanations
Choice: SHAP supplies the score explanation and deterministic natural-language summary; Claude is isolated to the synthetic credit-policy assistant (`backend/app/ml/explainer.py`, `backend/app/services/nl_summary.py`, `backend/app/services/claude_client.py`).
Why:
Alternative rejected:

## Audit logging design
Choice: Assessments are append-only SHA-256 hash-chained `AuditRecord` rows with a genesis hash and stored model/input/SHAP data (`backend/app/services/audit_logger.py`).
Why:
Alternative rejected:

## Drift detection approach
Choice: Population Stability Index compares audit-log feature distributions with quantile-binned training baselines; results are classified as stable, moderate, or significant (`backend/app/services/drift.py`).
Why:
Alternative rejected:

## Database schema
Choice: Existing five-table PostgreSQL schema: `users`, `applicants`, `audit_records`, `model_versions`, and `policy_docs` (`backend/app/models.py`).
Why:
Alternative rejected:

## Vector search
Choice: Embeddings are stored as JSON and cosine similarity is computed in Python through the `pg_cosine` backend (`backend/app/services/vector_store.py`).
Why:
Alternative rejected:
