# Results

Current values below come from the `v1` and `v1-mitigated` model runs written by `backend/app/ml/train.py` on 2026-08-19. Blank cells indicate metrics not recorded by the current training script.

## Model performance

| Metric | Model version | Timestamp | Value |
|---|---|---|---:|
| AUC | v1 | 2026-08-19T18:17:25.090562+00:00 | 0.8913 |
| Accuracy | v1 | 2026-08-19T18:17:25.090562+00:00 | 0.8672 |
| Precision | v1 | 2026-08-19T18:17:25.090562+00:00 | |
| Recall | v1 | 2026-08-19T18:17:25.090562+00:00 | |
| F1 | v1 | 2026-08-19T18:17:25.090562+00:00 | |
| Confusion matrix | v1 | 2026-08-19T18:17:25.090562+00:00 | |
| AUC | v1-mitigated | 2026-08-19T18:17:26.347946+00:00 | 0.8719 |
| Accuracy | v1-mitigated | 2026-08-19T18:17:26.347946+00:00 | 0.8608 |
| Precision | v1-mitigated | 2026-08-19T18:17:26.347946+00:00 | |
| Recall | v1-mitigated | 2026-08-19T18:17:26.347946+00:00 | |
| F1 | v1-mitigated | 2026-08-19T18:17:26.347946+00:00 | |
| Confusion matrix | v1-mitigated | 2026-08-19T18:17:26.347946+00:00 | |

## Fairness by region

| Model version | Timestamp | Region | Approval rate | Accuracy | False positive rate |
|---|---|---|---:|---:|---:|
| v1 | 2026-08-19T18:17:25.090562+00:00 | east | 0.7991 | 0.8731 | |
| v1 | 2026-08-19T18:17:25.090562+00:00 | north | 0.8456 | 0.8678 | |
| v1 | 2026-08-19T18:17:25.090562+00:00 | south | 0.7594 | 0.8518 | |
| v1 | 2026-08-19T18:17:25.090562+00:00 | west | 0.8290 | 0.8770 | |

## Before/after mitigation

| Run | Model version | Timestamp | AUC | Accuracy | Disparate-impact ratio | Four-fifths rule |
|---|---|---|---:|---:|---:|---|
| Baseline | v1 | 2026-08-19T18:17:25.090562+00:00 | 0.8913 | 0.8672 | 0.8981 | Pass |
| Mitigated | v1-mitigated | 2026-08-19T18:17:26.347946+00:00 | 0.8719 | 0.8608 | 0.9910 | Pass |
