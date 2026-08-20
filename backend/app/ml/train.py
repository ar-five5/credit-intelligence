"""Trains the credit risk model on synthetic alternative-data features and versions the artifact.

Run: python -m app.ml.train
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

from app.ml.features import FEATURE_COLUMNS
from app.ml.scorer import APPROVE_MAX

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "synthetic_applicants.csv"
MODELS_DIR = Path(__file__).resolve().parent.parent / "models_store"
BACKEND_ROOT = MODELS_DIR.parent.parent
N_DRIFT_BINS = 10
BACKGROUND_SAMPLE_SIZE = 100
DEFAULT_LABEL = 0
REPAID_LABEL = 1


def _quantile_baseline(series: pd.Series, n_bins: int = N_DRIFT_BINS) -> dict:
    """Reference distribution for PSI drift comparison — quantile bin edges + frequencies."""
    edges = np.unique(np.quantile(series, np.linspace(0, 1, n_bins + 1)))
    if len(edges) < 3:
        edges = np.linspace(series.min(), series.max() + 1e-9, 4)
    counts, edges = np.histogram(series, bins=edges)
    freqs = (counts / counts.sum()).tolist()
    return {"bin_edges": edges.tolist(), "frequencies": freqs}


# Proxy features whose values are suppressed by regional infra factors in generate_synthetic.py
# (not by true creditworthiness) — dropping them is the bias-mitigation strategy compared on the
# compliance dashboard against the baseline model. See docs/data-schema.md / bias.py.
MITIGATED_FEATURE_COLUMNS = [c for c in FEATURE_COLUMNS if c not in
                             ("utility_bill_timeliness", "device_app_tenure_months")]


def _false_positive_rate(labels: np.ndarray, predictions: np.ndarray) -> float:
    negatives = labels == DEFAULT_LABEL
    if not negatives.any():
        return 0.0
    false_positives = ((predictions == REPAID_LABEL) & negatives).sum()
    return float(false_positives / negatives.sum())


def _false_rejection_rate(labels: np.ndarray, approved: np.ndarray) -> float:
    """Fraction of actual repayers who were not approved (review or decline)."""
    positives = labels == REPAID_LABEL
    if not positives.any():
        return 0.0
    false_rejections = ((approved == 0) & positives).sum()
    return float(false_rejections / positives.sum())


def _class_metrics(labels: np.ndarray, predictions: np.ndarray, target_label: int) -> dict[str, float]:
    return {
        "precision": float(precision_score(labels, predictions, pos_label=target_label, zero_division=0)),
        "recall": float(recall_score(labels, predictions, pos_label=target_label, zero_division=0)),
        "f1": float(f1_score(labels, predictions, pos_label=target_label, zero_division=0)),
    }


#model-versioning
def train_and_version_model(version: str = "v1", feature_list: list[str] | None = None, is_active: bool = True) -> dict:
    feature_list = feature_list or FEATURE_COLUMNS
    df = pd.read_csv(DATA_PATH)
    X = df[feature_list].values
    y = df["true_label"].values
    regions = df["region"].values

    X_train, X_test, y_train, y_test, region_train, region_test = train_test_split(
        X, y, regions, test_size=0.25, random_state=42, stratify=y
    )

    model = GradientBoostingClassifier(random_state=42, n_estimators=150, max_depth=3)
    model.fit(X_train, y_train)

    proba_test = model.predict_proba(X_test)[:, 1]
    pred_test = (proba_test >= 0.5).astype(int)
    risk_test = 1.0 - proba_test
    approved_test = (risk_test < APPROVE_MAX).astype(int)
    auc = float(roc_auc_score(y_test, proba_test))
    accuracy = float(accuracy_score(y_test, pred_test))
    default_metrics = _class_metrics(y_test, pred_test, DEFAULT_LABEL)
    repaid_metrics = _class_metrics(y_test, pred_test, REPAID_LABEL)
    matrix = confusion_matrix(y_test, pred_test, labels=[DEFAULT_LABEL, REPAID_LABEL]).tolist()
    false_rejection_rate = _false_rejection_rate(y_test, approved_test)

    accuracy_by_group = {}
    approval_rate_by_group = {}
    false_positive_rate_by_group = {}
    default_recall_by_group = {}
    false_rejection_rate_by_group = {}
    for region in sorted(set(region_test)):
        mask = region_test == region
        accuracy_by_group[region] = float(accuracy_score(y_test[mask], pred_test[mask]))
        approval_rate_by_group[region] = float(approved_test[mask].mean())
        false_positive_rate_by_group[region] = _false_positive_rate(y_test[mask], pred_test[mask])
        default_recall_by_group[region] = 1.0 - false_positive_rate_by_group[region]
        false_rejection_rate_by_group[region] = _false_rejection_rate(y_test[mask], approved_test[mask])

    drift_baseline = {col: _quantile_baseline(df[col]) for col in feature_list}

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    artifact_path = MODELS_DIR / f"model_{version}.joblib"
    joblib.dump(model, artifact_path)

    rng = np.random.default_rng(42)
    bg_idx = rng.choice(len(X_train), size=min(BACKGROUND_SAMPLE_SIZE, len(X_train)), replace=False)
    background_path = MODELS_DIR / f"model_{version}.background.joblib"
    joblib.dump(X_train[bg_idx], background_path)

    meta = {
        "version": version,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "feature_list": feature_list,
        "metrics": {
            "label_definitions": {"default": DEFAULT_LABEL, "repaid": REPAID_LABEL},
            "auc": auc,
            "default_precision": default_metrics["precision"],
            "default_recall": default_metrics["recall"],
            "default_f1": default_metrics["f1"],
            "repaid_precision": repaid_metrics["precision"],
            "repaid_recall": repaid_metrics["recall"],
            "repaid_f1": repaid_metrics["f1"],
            "confusion_matrix": matrix,
            "accuracy": accuracy,
            "accuracy_by_group": accuracy_by_group,
            "approval_rate_by_group": approval_rate_by_group,
            "false_positive_rate_by_group": false_positive_rate_by_group,
            "default_recall_by_group": default_recall_by_group,
            "false_rejection_rate": false_rejection_rate,
            "false_rejection_rate_by_group": false_rejection_rate_by_group,
        },
        "drift_baseline": drift_baseline,
        "artifact_path": artifact_path.relative_to(BACKEND_ROOT).as_posix(),
        "background_path": background_path.relative_to(BACKEND_ROOT).as_posix(),
        "is_active": is_active,
    }
    meta_path = MODELS_DIR / f"model_{version}.meta.json"
    meta_path.write_text(json.dumps(meta, indent=2))

    return meta


def main() -> None:
    meta = train_and_version_model("v1")
    print(
        f"Trained {meta['version']}: AUC={meta['metrics']['auc']:.3f} "
        f"default_precision={meta['metrics']['default_precision']:.3f} "
        f"default_recall={meta['metrics']['default_recall']:.3f} "
        f"default_F1={meta['metrics']['default_f1']:.3f} "
        f"accuracy={meta['metrics']['accuracy']:.3f}"
    )
    print("Accuracy by region:", meta["metrics"]["accuracy_by_group"])

    # Bias-mitigation comparison variant — never used for live scoring (is_active=False),
    # only read by services/bias.py to show the compliance dashboard a real before/after.
    mitigated = train_and_version_model(
        "v1-mitigated", feature_list=MITIGATED_FEATURE_COLUMNS, is_active=False
    )
    print(
        f"Trained {mitigated['version']} (bias-mitigation comparison, not used for live scoring): "
        f"AUC={mitigated['metrics']['auc']:.3f} "
        f"default_precision={mitigated['metrics']['default_precision']:.3f} "
        f"default_recall={mitigated['metrics']['default_recall']:.3f} "
        f"default_F1={mitigated['metrics']['default_f1']:.3f} "
        f"accuracy={mitigated['metrics']['accuracy']:.3f}"
    )


if __name__ == "__main__":
    main()
