from app.data.generate_synthetic import generate_synthetic_applicants
from app.ml.features import FEATURE_COLUMNS
from app.ml.train import MITIGATED_FEATURE_COLUMNS


def test_generator_shape_and_default_rate():
    df = generate_synthetic_applicants()

    assert df.shape[0] == 10_000
    assert set(FEATURE_COLUMNS).issubset(df.columns)
    assert df["region"].nunique() == 4
    assert df["is_synthetic"].all()

    default_rate = 1 - df["true_label"].mean()
    assert 0.15 <= default_rate <= 0.20


def test_region_correlates_with_proxy_features_not_label():
    df = generate_synthetic_applicants()
    grouped = df.groupby("region")[[
        "utility_bill_timeliness",
        "device_app_tenure_months",
        "true_label",
    ]].mean()

    assert grouped["utility_bill_timeliness"].max() - grouped["utility_bill_timeliness"].min() > 0.15
    assert grouped["device_app_tenure_months"].max() - grouped["device_app_tenure_months"].min() > 5
    assert grouped["true_label"].max() - grouped["true_label"].min() < 0.08


def test_region_is_absent_from_all_model_feature_lists():
    feature_lists = [FEATURE_COLUMNS, MITIGATED_FEATURE_COLUMNS]

    assert all("region" not in feature_list for feature_list in feature_lists)
