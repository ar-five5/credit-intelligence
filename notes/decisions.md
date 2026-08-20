# Decisions

## Model algorithm
Choice: Versioned `GradientBoostingClassifier`; live model `v1` and comparison model `v1-mitigated` (`backend/app/ml/train.py`).
Why: Tabular data with ~10k rows and non-linear feature interactions is where gradient boosting is strongest, and it handles the mixed scales of our alternative-data features without preprocessing. Critically, it is compatible with SHAP, so every decision stays individually explainable — a neural network on this data would gain nothing and cost us transparency. Versioning both models lets us show the fairness/accuracy tradeoff as a real measured comparison rather than an assertion.
Alternative rejected: Logistic regression / a traditional scorecard. It is inherently interpretable and regulators tend to prefer it, which is a genuine argument in its favour. We chose boosting for the accuracy gain and accepted the cost of needing SHAP to recover explainability. In a production credit setting that tradeoff is worth revisiting.

## Fairness metric
Choice: Approval-rate disparate-impact ratio, calculated as the lowest regional approval rate divided by the highest, with the four-fifths threshold (`backend/app/services/bias.py`).
Why: Disparate impact and the four-fifths rule are the standard the regulator actually applies, so it is the first thing that has to be measured. But it is not sufficient on its own, and our own numbers demonstrate why: DI passes at 0.898 while error rates diverge sharply by region — south has the highest false rejection rate (0.1280) and north the worst default recall (0.414). A single ratio shows neither. We therefore report DI as the compliance check and error-rate parity alongside it as the substantive fairness measure.
Alternative rejected: Equalised odds as the primary metric. It is arguably the more meaningful measure, but it cannot be the headline because it is not what a regulator asks for. We also could not optimise for both — equal approval rates and equal error rates are mathematically incompatible when base rates differ across groups, so choosing one and stating the cost was unavoidable.

## Feature selection
Choice: Seven alternative-data features from `FEATURE_COLUMNS`; the mitigated comparison drops utility timeliness and device/app tenure (`backend/app/ml/train.py`, `backend/app/ml/features.py`).
Why: Every feature had to be defensible to a regulator as a plausible signal of repayment behaviour rather than a proxy for identity. Payment-regularity signals carry most of the predictive weight, which is the intuitive result — consistent payment of existing obligations predicts consistent payment of new ones. The two features dropped in the mitigated model are the two most strongly correlated with region, so removing them tests directly how much of the model's disparity flows through those channels.
Alternative rejected: Including social-graph signals, which the problem statement mentions. We excluded them because creditworthiness inferred from a person's associations is difficult to justify to a regulator and creates a discrimination surface we could not audit.

## Exclusion of region
Choice: `region` is retained as a protected attribute for measurement and is excluded from all model feature lists (`backend/app/ml/features.py`).
Why: Excluding a protected attribute from the feature set is necessary but nowhere near sufficient — this is the central finding of the project. Region correlates with device tenure and utility timeliness in our data, so the model learns regional disadvantage through those features while never seeing region itself. That is proxy discrimination, and it is invisible unless you retain the attribute specifically to measure against it. Fairness auditing requires holding the protected attribute; fairness in decisioning requires not using it.
Alternative rejected: Dropping region from the dataset entirely. That is the naive reading of "don't use protected attributes," and it would have made bias measurement impossible — we would have had a biased model and no instrument capable of detecting it.

## Missing-value handling
Choice: No imputation is applied; scoring requires every feature and validates its numeric range (`backend/app/ml/features.py`).
Why: An imputed value is a guess presented as evidence. In a lending decision that guess can move a score, and it would then appear in the SHAP explanation as though it were an observed fact about the applicant — the system would be justifying a rejection using data it invented. Requiring complete input keeps every explanation traceable to something actually measured.
Alternative rejected: Median or model-based imputation to increase coverage. This is the honest limitation of the current build: real thin-file applicants have genuine data gaps, and strict completeness excludes exactly the population the product targets. The right production answer is a missingness indicator so the model can treat "no rent history" as informative in itself, rather than either guessing or refusing.

## Synthetic data approach
Choice: Seeded NumPy generation with 10,000 synthetic applicants, region-correlated proxy features, and region-independent labels (`backend/app/data/generate_synthetic.py`).
Why: No real alternative-data credit dataset was available, and using one would raise privacy issues we could not resolve in the timeframe. Synthetic generation also let us construct the specific condition we needed to study: features correlated with region, labels not correlated with region. That means any disparity the model produces is unambiguously proxy discrimination rather than a real difference in creditworthiness — which a real dataset could never establish cleanly. The seed makes every reported number reproducible.
Alternative rejected: Adapting a public credit dataset such as German Credit or Lending Club. Both lack alternative-data signals entirely, and neither would have let us isolate proxy effects from genuine base-rate differences. The default rate was separately tuned from 43.6% to 18.11% to sit in a realistic range for a lending portfolio.

## LLM role in explanations
Choice: SHAP supplies the score explanation and a deterministic natural-language summary; Claude is isolated to the synthetic credit-policy assistant (`backend/app/ml/explainer.py`, `backend/app/services/nl_summary.py`, `backend/app/services/claude_client.py`).
Why: An LLM that generates its own account of why an application was declined can produce a fluent explanation that does not match what the model did — meaning the system would be lying to a rejected applicant, and doing so persuasively. The natural-language summary is therefore derived deterministically from SHAP values, so the text and the chart cannot disagree. The LLM is confined to answering questions about policy documents, where it has no influence on any decision.
Alternative rejected: LLM-generated explanations from the raw feature values. More natural-sounding output, and unacceptable risk: an explanation that contradicts the model is the worst available failure mode in credit decisioning.

## Audit logging design
Choice: Assessments are append-only SHA-256 hash-chained `AuditRecord` rows with a genesis hash, storing model version, inputs, and SHAP output (`backend/app/services/audit_logger.py`).
Why: The regulator's real question is "justify a decision you made eight months ago," and it is only answerable if the model version and the exact inputs were captured at decision time — a later retrain would otherwise produce a different explanation for the same application. Hash chaining makes tampering detectable: altering any historical record breaks every subsequent hash, so the log can be shown to be intact rather than merely asserted to be.
Alternative rejected: Ordinary mutable audit rows. Simpler, and sufficient for debugging, but it gives no evidence that a record has not been edited after the fact — which is precisely the property an audit trail exists to provide.

## Drift detection approach
Choice: Population Stability Index compares audit-log feature distributions against quantile-binned training baselines; results classified stable / moderate / significant (`backend/app/services/drift.py`).
Why: A credit model degrades silently — the applicant population shifts, the model keeps returning confident scores, and nothing surfaces until losses appear months later. PSI is the standard measure in credit risk with well-understood thresholds, so the output is interpretable to a risk function without explanation. Computing it against the live audit log means monitoring reuses the same records that serve compliance.
Alternative rejected: Waiting for outcome-based performance monitoring. That is the more direct signal, but repayment outcomes take months to mature, so it detects degradation long after it starts affecting applicants. Input drift is the early warning.

## Database schema
Choice: Existing five-table PostgreSQL schema — `users`, `applicants`, `audit_records`, `model_versions`, `policy_docs` (`backend/app/models.py`).
Why: Alternative signals sit directly on `applicants` because they are one-to-one with an applicant and never queried independently — normalising them into a separate table would add a join to every scoring request for no benefit. `model_versions` is separate and deliberate: it is what makes historical decisions reproducible, since each audit record points at the exact model that produced it.
Alternative rejected: A normalised split of signals and outcomes into separate tables. Cleaner in the abstract, but it would have added joins to the hot path without changing what the system can do.

## Vector search
Choice: Embeddings stored as JSON with cosine similarity computed in Python via the `pg_cosine` backend (`backend/app/services/vector_store.py`).
Why: The corpus is a small set of policy documents, so exact similarity in Python is fast enough and adds no operational dependency. pgvector would matter at a scale this project does not reach, and installing it would have consumed time better spent on the fairness measurement.
Alternative rejected: pgvector, which the brief mentions. The interface is abstracted so it could be swapped in without touching calling code. Worth noting that the core credit model uses no retrieval at all — it is tabular ML, and vector search here serves only the policy assistant.