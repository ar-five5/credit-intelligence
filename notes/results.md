# Results

Current values below come from the `v1` and `v1-mitigated` model runs written by `backend/app/ml/train.py` on 2026-08-19. Performance and regional metrics use the stratified held-out test split. Confusion matrices are ordered as `[[TN, FP], [FN, TP]]`.

## Model performance

| Metric | Model version | Timestamp | Value |
|---|---|---|---:|
| AUC | v1 | 2026-08-19T18:28:29.005999+00:00 | 0.8913 |
| Precision | v1 | 2026-08-19T18:28:29.005999+00:00 | 0.8943 |
| Recall | v1 | 2026-08-19T18:28:29.005999+00:00 | 0.9502 |
| F1 | v1 | 2026-08-19T18:28:29.005999+00:00 | 0.9214 |
| Confusion matrix | v1 | 2026-08-19T18:28:29.005999+00:00 | `[[223, 230], [102, 1945]]` |
| Accuracy | v1 | 2026-08-19T18:28:29.005999+00:00 | 0.8672 |
| AUC | v1-mitigated | 2026-08-19T18:28:30.228707+00:00 | 0.8719 |
| Precision | v1-mitigated | 2026-08-19T18:28:30.228707+00:00 | 0.8863 |
| Recall | v1-mitigated | 2026-08-19T18:28:30.228707+00:00 | 0.9521 |
| F1 | v1-mitigated | 2026-08-19T18:28:30.228707+00:00 | 0.9180 |
| Confusion matrix | v1-mitigated | 2026-08-19T18:28:30.228707+00:00 | `[[203, 250], [98, 1949]]` |
| Accuracy | v1-mitigated | 2026-08-19T18:28:30.228707+00:00 | 0.8608 |

## Fairness by region

| Model version | Timestamp | Region | Approval rate | Accuracy | False positive rate |
|---|---|---|---:|---:|---:|
| v1 | 2026-08-19T18:28:29.005999+00:00 | east | 0.8071 | 0.8731 | 0.4900 |
| v1 | 2026-08-19T18:28:29.005999+00:00 | north | 0.8416 | 0.8678 | 0.5859 |
| v1 | 2026-08-19T18:28:29.005999+00:00 | south | 0.7638 | 0.8518 | 0.4298 |
| v1 | 2026-08-19T18:28:29.005999+00:00 | west | 0.8330 | 0.8770 | 0.5135 |
| v1-mitigated | 2026-08-19T18:28:30.228707+00:00 | east | 0.8105 | 0.8731 | 0.5300 |
| v1-mitigated | 2026-08-19T18:28:30.228707+00:00 | north | 0.8292 | 0.8526 | 0.5859 |
| v1-mitigated | 2026-08-19T18:28:30.228707+00:00 | south | 0.8143 | 0.8567 | 0.5263 |
| v1-mitigated | 2026-08-19T18:28:30.228707+00:00 | west | 0.8172 | 0.8629 | 0.5586 |

## Before/after mitigation

| Run | Model version | Timestamp | AUC | Accuracy | Disparate-impact ratio | Four-fifths rule |
|---|---|---|---:|---:|---:|---|
| Baseline | v1 | 2026-08-19T18:28:29.005999+00:00 | 0.8913 | 0.8672 | 0.8981 | Pass |
| Mitigated | v1-mitigated | 2026-08-19T18:28:30.228707+00:00 | 0.8719 | 0.8608 | 0.9910 | Pass |

## Fairness gap versus old data

The previous 1,000-row `v1` run recorded a disparate-impact ratio of `0.767` in `HANDOVER.md`. The refreshed 10,000-row `v1` run is `0.8981`, an improvement of `0.1311`; the regional approval-rate gap narrowed rather than widened.
