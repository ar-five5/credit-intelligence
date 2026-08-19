"""Turns raw alternative-data signals into the ordered feature vector the model consumes.

Single source of truth for the feature list — synthetic data generation, training, and
scoring all import FEATURE_COLUMNS from here so they can never drift out of sync.
"""
import numpy as np

FEATURE_COLUMNS = [
    "mobile_recharge_freq",
    "mobile_recharge_regularity",
    "utility_bill_timeliness",
    "upi_txn_count",
    "upi_txn_variance",
    "rent_payment_consistency",
    "device_app_tenure_months",
]

FEATURE_RANGES = {
    "mobile_recharge_freq": (0.0, 15.0),
    "mobile_recharge_regularity": (0.0, 1.0),
    "utility_bill_timeliness": (0.0, 1.0),
    "upi_txn_count": (0, 300),
    "upi_txn_variance": (0.0, 1.0),
    "rent_payment_consistency": (0.0, 1.0),
    "device_app_tenure_months": (0, 60),
}


#alternative-data-aggregation
def build_feature_vector(raw: dict) -> np.ndarray:
    """Validate + order raw alt-data signals into the model's expected input vector."""
    values = []
    for name in FEATURE_COLUMNS:
        if name not in raw:
            raise ValueError(f"Missing required alternative-data feature: {name}")
        lo, hi = FEATURE_RANGES[name]
        value = float(raw[name])
        if not (lo <= value <= hi):
            raise ValueError(f"{name}={value} out of expected range [{lo}, {hi}]")
        values.append(value)
    return np.array(values, dtype=float)


def feature_dict(vector: np.ndarray) -> dict:
    return {name: float(v) for name, v in zip(FEATURE_COLUMNS, vector)}
