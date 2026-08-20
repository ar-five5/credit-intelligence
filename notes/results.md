# Results

Current values below come from the `v1` and `v1-mitigated` model runs written by `backend/app/ml/train.py` on 2026-08-20. Performance and regional metrics use the stratified held-out test split.

**Label mapping: `0 = default` (did not repay) · `1 = repaid`.** Confusion matrices are ordered as `[[TN, FP], [FN, TP]]` with **default as the negative class** — row 0 is actual defaults, row 1 is actual repayers.

## Headline — default-class detection

The `default` class (label 0) is the risk-relevant one: it is what the model exists to catch, and it is the minority class (~18% of test rows). **These are the numbers to quote as model quality** — not the repayer-class numbers below, which describe the majority class and will always look stronger.

| Metric | v1 | v1-mitigated |
|---|---:|---:|
| Default precision | 0.6862 | 0.6744 |
| Default recall | 0.4923 | 0.4481 |
| Default F1 | 0.5733 | 0.5385 |

## Class-independent

| Metric | Model version | Timestamp | Value |
|---|---|---|---:|
| AUC | v1 | 2026-08-20T06:59:52.130316+00:00 | 0.8913 |
| Accuracy | v1 | 2026-08-20T06:59:52.130316+00:00 | 0.8672 |
| Confusion matrix | v1 | 2026-08-20T06:59:52.130316+00:00 | `[[223, 230], [102, 1945]]` |
| AUC | v1-mitigated | 2026-08-20T06:59:53.620055+00:00 | 0.8719 |
| Accuracy | v1-mitigated | 2026-08-20T06:59:53.620055+00:00 | 0.8608 |
| Confusion matrix | v1-mitigated | 2026-08-20T06:59:53.620055+00:00 | `[[203, 250], [98, 1949]]` |

## Repayer-class metrics (majority class — NOT a headline result)

> These describe the `repaid` class (label 1, ~82% of test rows). High scores here are expected from class imbalance alone and must not be quoted as overall model quality — use the default-class numbers above for that.

| Metric | v1 | v1-mitigated |
|---|---:|---:|
| Repaid precision | 0.8943 | 0.8863 |
| Repaid recall | 0.9502 | 0.9521 |
| Repaid F1 | 0.9214 | 0.9180 |

## Fairness by region

| Model version | Region | Approval rate | Accuracy | False approval rate ᵃ | Default recall ᵇ | False rejection rate ᶜ |
|---|---|---:|---:|---:|---:|---:|
| v1 | east | 0.8071 | 0.8731 | 0.4900 | 0.5100 | 0.0998 |
| v1 | north | 0.8416 | 0.8678 | 0.5859 | 0.4141 | 0.0669 |
| v1 | south | 0.7638 | 0.8518 | 0.4298 | 0.5702 | 0.1280 |
| v1 | west | 0.8330 | 0.8770 | 0.5135 | 0.4865 | 0.0524 |
| v1-mitigated | east | 0.8105 | 0.8731 | 0.5300 | 0.4700 | 0.0978 |
| v1-mitigated | north | 0.8292 | 0.8526 | 0.5859 | 0.4141 | 0.0920 |
| v1-mitigated | south | 0.8143 | 0.8567 | 0.5263 | 0.4737 | 0.1000 |
| v1-mitigated | west | 0.8172 | 0.8629 | 0.5586 | 0.4414 | 0.0852 |

Timestamps: v1 = `2026-08-20T06:59:52.130316+00:00`, v1-mitigated = `2026-08-20T06:59:53.620055+00:00`.

ᵃ Actual defaulters predicted repaid, at the **0.5 classifier cutoff** on `predict_proba`.
ᵇ Actual defaulters correctly predicted default — definitionally `1 − false approval rate`; not independent evidence, shown for reference only.
ᶜ Actual repayers not approved (sent to review or declined), at the **0.35 approval cutoff** (`APPROVE_MAX`). **This uses a different cutoff from the false approval rate column (0.35 vs 0.5) — do not read the two as a matched pair.**

Global (all-region) false rejection rate: v1 = 0.0865, v1-mitigated = 0.0938.

## Before/after mitigation

| Run | Model version | Timestamp | AUC | Accuracy | Disparate-impact ratio | Four-fifths rule |
|---|---|---|---:|---:|---:|---|
| Baseline | v1 | 2026-08-20T06:59:52.130316+00:00 | 0.8913 | 0.8672 | 0.8981 | Pass |
| Mitigated | v1-mitigated | 2026-08-20T06:59:53.620055+00:00 | 0.8719 | 0.8608 | 0.9910 | Pass |

## Fairness gap versus old data

The previous 1,000-row `v1` run recorded a disparate-impact ratio of `0.767` in `HANDOVER.md`. The refreshed 10,000-row `v1` run is `0.8981`, an improvement of `0.1311`; the regional approval-rate gap narrowed rather than widened.
