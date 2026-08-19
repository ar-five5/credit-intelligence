import numpy as np
import pytest

from app.ml.features import FEATURE_COLUMNS, build_feature_vector, feature_dict

VALID_RAW = {
    "mobile_recharge_freq": 3.2,
    "mobile_recharge_regularity": 0.81,
    "utility_bill_timeliness": 0.93,
    "upi_txn_count": 47,
    "upi_txn_variance": 0.22,
    "rent_payment_consistency": 0.88,
    "device_app_tenure_months": 14,
}


def test_build_feature_vector_preserves_column_order():
    vector = build_feature_vector(VALID_RAW)
    assert isinstance(vector, np.ndarray)
    for i, name in enumerate(FEATURE_COLUMNS):
        assert vector[i] == pytest.approx(VALID_RAW[name])


def test_build_feature_vector_missing_feature_raises():
    incomplete = dict(VALID_RAW)
    del incomplete["upi_txn_count"]
    with pytest.raises(ValueError, match="upi_txn_count"):
        build_feature_vector(incomplete)


def test_build_feature_vector_out_of_range_raises():
    bad = dict(VALID_RAW)
    bad["utility_bill_timeliness"] = 1.5  # out of [0, 1]
    with pytest.raises(ValueError, match="utility_bill_timeliness"):
        build_feature_vector(bad)


def test_feature_dict_roundtrips_vector():
    vector = build_feature_vector(VALID_RAW)
    restored = feature_dict(vector)
    assert restored == pytest.approx(VALID_RAW)
