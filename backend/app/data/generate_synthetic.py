"""Generate synthetic alternative-data applicants with a deliberate proxy-discrimination pattern.

Design: `true_label` (ground-truth creditworthiness) is generated independently of region.
But two infra-sensitive features (utility_bill_timeliness, device_app_tenure_months) are
suppressed in under-served regions via REGION_INFRA_FACTOR — modeling real infrastructure
access gaps, not actual repayment differences. The model never sees `region`, yet because it
learns from these suppressed proxies, its predictions end up correlated with region anyway.
This is what the compliance dashboard (approval/accuracy by group) is built to surface.

ALL DATA IS SYNTHETIC. No real applicants, no real PII.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from app.ml.features import FEATURE_COLUMNS  # single source of truth for feature names

RNG_SEED = 42
N_APPLICANTS = 10_000
DEFAULT_REPAYMENT_THRESHOLD = 0.37
REGIONS = ["north", "south", "east", "west"]
REGION_WEIGHTS = [0.28, 0.24, 0.24, 0.24]
# Infra disadvantage factor — suppresses infra-sensitive proxies only, NOT true creditworthiness.
REGION_INFRA_FACTOR = {"north": 1.00, "west": 0.90, "east": 0.68, "south": 0.55}


def _clip01(x: np.ndarray) -> np.ndarray:
    return np.clip(x, 0.0, 1.0)


#alternative-data-aggregation
def generate_synthetic_applicants(n: int = N_APPLICANTS, seed: int = RNG_SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    region = rng.choice(REGIONS, size=n, p=REGION_WEIGHTS)
    infra = np.array([REGION_INFRA_FACTOR[r] for r in region])

    # Latent, region-independent true creditworthiness (0-1) — ground truth for true_label.
    true_propensity = _clip01(rng.normal(0.55, 0.18, n))

    # Behavioral features driven by true_propensity + idiosyncratic noise (region-independent).
    mobile_recharge_freq = np.round(np.clip(rng.normal(2 + 3 * true_propensity, 1.0, n), 0.2, 8), 2)
    mobile_recharge_regularity = _clip01(rng.normal(0.4 + 0.5 * true_propensity, 0.15, n))
    upi_txn_count = np.round(np.clip(rng.normal(10 + 60 * true_propensity, 15, n), 0, 200)).astype(int)
    upi_txn_variance = _clip01(rng.normal(0.5 - 0.3 * true_propensity, 0.15, n))
    rent_payment_consistency = _clip01(rng.normal(0.35 + 0.55 * true_propensity, 0.15, n))

    # Infra-sensitive proxies: suppressed in under-served regions, independent of true_propensity.
    utility_true = _clip01(rng.normal(0.35 + 0.55 * true_propensity, 0.15, n))
    utility_bill_timeliness = _clip01(utility_true * infra + rng.normal(0, 0.03, n))

    tenure_true = np.clip(rng.normal(6 + 30 * true_propensity, 8, n), 0, 48)
    device_app_tenure_months = np.round(np.clip(tenure_true * infra, 0, 48)).astype(int)

    # Ground truth from the REGION-INDEPENDENT latent propensity (not the suppressed proxies).
    true_label = (
        true_propensity + rng.normal(0, 0.08, n) >= DEFAULT_REPAYMENT_THRESHOLD
    ).astype(int)

    df = pd.DataFrame({
        "applicant_id": [f"SYN-{i:05d}" for i in range(1, n + 1)],
        "region": region,
        "mobile_recharge_freq": mobile_recharge_freq,
        "mobile_recharge_regularity": mobile_recharge_regularity,
        "utility_bill_timeliness": utility_bill_timeliness,
        "upi_txn_count": upi_txn_count,
        "upi_txn_variance": upi_txn_variance,
        "rent_payment_consistency": rent_payment_consistency,
        "device_app_tenure_months": device_app_tenure_months,
        "true_label": true_label,
        "is_synthetic": True,
    })
    assert list(FEATURE_COLUMNS) == [c for c in df.columns if c in FEATURE_COLUMNS], (
        "Generated columns drifted from app.ml.features.FEATURE_COLUMNS"
    )
    return df


def main() -> None:
    df = generate_synthetic_applicants()
    out_path = Path(__file__).parent / "synthetic_applicants.csv"
    df.to_csv(out_path, index=False)
    print(f"Wrote {len(df)} synthetic applicants -> {out_path}")
    print(df.groupby("region")[["utility_bill_timeliness", "device_app_tenure_months", "true_label"]].mean())


if __name__ == "__main__":
    main()
