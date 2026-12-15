
from pathlib import Path

import json
import os


BASE_DIR = Path(__file__).resolve().parents[3]

DATA_DIR = BASE_DIR / "data" / "processed"

SPLITS_DIR = DATA_DIR / "splits"

MODELS_DIR = BASE_DIR / "artifacts" / "models"

REPORTS_DIR = BASE_DIR / "reports" / "ml"

TRAIN_PATH = SPLITS_DIR / "train.parquet"

VALIDATION_PATH = SPLITS_DIR / "validation.parquet"

TEST_PATH = SPLITS_DIR / "test.parquet"

SPLIT_REPORT_PATH = (
    BASE_DIR / "reports" / "dataset_split_report.json"
)

PIPELINE_REPORT_PATH = (
    BASE_DIR / "reports"
    / "pipeline_verification_report.json"
)

RANDOM_STATE = 42

N_JOBS = min(4, os.cpu_count() or 1)

MODEL_VERSION = "1.0.0"

TARGET_COLUMN = "is_fraud"

SPLIT_COLUMN = "step"


NUMERIC_FEATURES = [
    "amount",
    "log_amount",
    "sender_old_balance",
    "receiver_old_balance",
    "amount_balance_ratio",
    "sender_zero_balance",
    "receiver_zero_balance",
    "exceeds_sender_balance",
    "hour_of_day",
    "is_night_transaction",
    "is_merchant_receiver"
]

CATEGORICAL_FEATURES = [
    "transaction_type"
]

FEATURE_COLUMNS = [
    *NUMERIC_FEATURES,
    *CATEGORICAL_FEATURES
]

FORBIDDEN_FEATURES = {
    "is_fraud",
    "is_flagged_fraud",
    "sender_new_balance",
    "receiver_new_balance",
    "sender_account",
    "receiver_account",
    "step"
}

PRIMARY_METRIC = "average_precision"

EVALUATION_METRICS = [
    "accuracy",
    "precision",
    "recall",
    "f1_score",
    "roc_auc",
    "average_precision",
    "false_positive_rate"
]


def initialize_ml_directories():

    MODELS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )


def validate_ml_configuration():

    required_files = [
        TRAIN_PATH,
        VALIDATION_PATH,
        TEST_PATH,
        SPLIT_REPORT_PATH,
        PIPELINE_REPORT_PATH
    ]

    for path in required_files:

        if not path.is_file():
            raise FileNotFoundError(
                f"Required file missing: {path}"
            )

    with PIPELINE_REPORT_PATH.open(
        "r", encoding="utf-8"
    ) as file:

        pipeline_report = json.load(file)

    if (
        pipeline_report.get("status") != "PASSED"
        or pipeline_report.get("failed_checks") != 0
    ):
        raise ValueError(
            "Data engineering pipeline has not passed"
        )

    if FORBIDDEN_FEATURES.intersection(
        FEATURE_COLUMNS
    ):
        raise ValueError(
            "Potential data leakage detected"
        )

    if len(FEATURE_COLUMNS) != 12:
        raise ValueError(
            "Unexpected feature count"
        )

    with SPLIT_REPORT_PATH.open(
        "r", encoding="utf-8"
    ) as file:

        split_report = json.load(file)

    if set(split_report["feature_columns"]) != set(
        FEATURE_COLUMNS
    ):
        raise ValueError(
            "Feature configuration mismatch"
        )

    if split_report.get("split_strategy") != "chronological":
        raise ValueError(
            "Invalid dataset splitting strategy"
        )

    if split_report.get("resampling_applied") is not False:
        raise ValueError(
            "Unexpected dataset resampling"
        )

    weight = float(split_report["scale_pos_weight"])

    if weight <= 0:
        raise ValueError("Invalid class weight")

    initialize_ml_directories()

    return {
        "status": "PASSED",
        "model_version": MODEL_VERSION,
        "total_features": len(FEATURE_COLUMNS),
        "numeric_features": len(NUMERIC_FEATURES),
        "categorical_features": len(
            CATEGORICAL_FEATURES
        ),
        "random_state": RANDOM_STATE,
        "cpu_workers": N_JOBS,
        "scale_pos_weight": weight,
        "primary_metric": PRIMARY_METRIC
    }


if __name__ == "__main__":

    print("=" * 70)
    print("FINGUARD 360 - ML CONFIGURATION")
    print("=" * 70)

    configuration = validate_ml_configuration()

    for key, value in configuration.items():

        print(f"{key}: {value}")

    print("\n[PASS] Dataset files verified")
    print("[PASS] Data engineering verification")
    print("[PASS] Feature configuration validated")
    print("[PASS] Known leakage columns excluded")
    print("[PASS] ML directories initialized")

    print("\n" + "=" * 70)
    print("ML CONFIGURATION COMPLETED SUCCESSFULLY")
    print("=" * 70)
