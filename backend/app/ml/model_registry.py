"""Reads versioned model artifacts from disk. Score responses and audit records always stamp
the version returned by get_active_version() so past decisions stay reproducible after retraining.
"""
import json
from functools import lru_cache
from pathlib import Path

import joblib

MODELS_DIR = Path(__file__).resolve().parent.parent / "models_store"
BACKEND_ROOT = MODELS_DIR.parent.parent


def _meta_path(version: str) -> Path:
    return MODELS_DIR / f"model_{version}.meta.json"


#model-versioning
def get_active_version() -> str:
    candidates = sorted(MODELS_DIR.glob("model_*.meta.json"))
    if not candidates:
        raise FileNotFoundError("No trained models found. Run `python -m app.ml.train` first.")
    active = [c for c in candidates if json.loads(c.read_text()).get("is_active")]
    chosen = active[-1] if active else candidates[-1]
    return json.loads(chosen.read_text())["version"]


def get_meta(version: str) -> dict:
    path = _meta_path(version)
    if not path.exists():
        raise FileNotFoundError(f"No metadata for model version={version}.")
    return json.loads(path.read_text())


@lru_cache(maxsize=4)
def load_model(version: str):
    meta = get_meta(version)
    return joblib.load(BACKEND_ROOT / meta["artifact_path"])


@lru_cache(maxsize=4)
def load_background(version: str):
    meta = get_meta(version)
    return joblib.load(BACKEND_ROOT / meta["background_path"])


def list_versions() -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(MODELS_DIR.glob("model_*.meta.json"))]
