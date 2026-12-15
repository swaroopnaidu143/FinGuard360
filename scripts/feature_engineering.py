
from pathlib import Path

import json
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_PATH = (
    BASE_DIR / "data" / "processed"
    / "paysim_cleaned.parquet"
)

OUTPUT_PATH = (
    BASE_DIR / "data" / "processed"
    / "paysim_features.parquet"
)

REPORT_PATH = (
    BASE_DIR / "reports"
    / "feature_engineering_report.json"
)


FEATURE_COLUMNS = [
    "amount",
    "log_amount",
    "transaction_type",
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

TARGET_COLUMN = "is_fraud"


def feature_engineering():

    print("=" * 70)
    print("FINGUARD 360 - FEATURE ENGINEERING")
    print("=" * 70)

    if not INPUT_PATH.exists():
        raise FileNotFoundError(INPUT_PATH)

    print("\n[1] Loading cleaned dataset")

    df = pd.read_parquet(
        INPUT_PATH,
        columns=[
            "step",
            "transaction_type",
            "amount",
            "sender_old_balance",
            "receiver_old_balance",
            "receiver_account",
            "is_fraud"
        ]
    )

    print(f"Total records: {len(df):,}")

    print("\n[2] Creating logarithmic amount feature")

    df["log_amount"] = np.log1p(
        df["amount"]
    )

    print("[PASS] log_amount")

    print("\n[3] Creating balance ratio feature")

    df["amount_balance_ratio"] = np.divide(
        df["amount"].to_numpy(),
        df["sender_old_balance"].to_numpy(),
        out=np.zeros(len(df), dtype=np.float64),
        where=df["sender_old_balance"].to_numpy() > 0
    )

    print("[PASS] amount_balance_ratio")

    print("\n[4] Creating balance indicators")

    df["sender_zero_balance"] = (
        df["sender_old_balance"] == 0
    ).astype("int8")

    df["receiver_zero_balance"] = (
        df["receiver_old_balance"] == 0
    ).astype("int8")

    df["exceeds_sender_balance"] = (
        df["amount"] > df["sender_old_balance"]
    ).astype("int8")

    print("[PASS] sender_zero_balance")
    print("[PASS] receiver_zero_balance")
    print("[PASS] exceeds_sender_balance")

    print("\n[5] Creating time-based features")

    df["hour_of_day"] = (
        (df["step"] - 1) % 24
    ).astype("int8")

    df["is_night_transaction"] = (
        df["hour_of_day"].between(0, 5)
    ).astype("int8")

    print("[PASS] hour_of_day")
    print("[PASS] is_night_transaction")

    print("\n[6] Creating merchant indicator")

    df["is_merchant_receiver"] = (
        df["receiver_account"]
        .str.startswith("M")
        .astype("int8")
    )

    print("[PASS] is_merchant_receiver")

    print("\n[7] Selecting final features")

    final_columns = [
        "step",
        *FEATURE_COLUMNS,
        TARGET_COLUMN
    ]

    df = df[final_columns].copy()

    print("\n[8] Validating engineered features")

    if df.isna().any().any():
        raise ValueError(
            "Missing values detected"
        )

    numeric_columns = df.select_dtypes(
        include=[np.number]
    ).columns

    for column in numeric_columns:

        if not np.isfinite(df[column]).all():
            raise ValueError(
                f"Invalid numeric values in {column}"
            )

    forbidden_columns = {
        "sender_new_balance",
        "receiver_new_balance",
        "is_flagged_fraud",
        "sender_account",
        "receiver_account"
    }

    if forbidden_columns.intersection(df.columns):
        raise ValueError(
            "Potential leakage columns detected"
        )

    if not df[TARGET_COLUMN].isin([0, 1]).all():
        raise ValueError("Invalid target labels")

    print("[PASS] No missing values")
    print("[PASS] No infinite values")
    print("[PASS] Known leakage columns excluded")
    print("[PASS] Valid target labels")

    print("\n[9] Saving engineered dataset")

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_parquet(
        OUTPUT_PATH,
        index=False,
        compression="snappy"
    )

    report = {
        "project": "FinGuard 360",
        "total_records": len(df),
        "total_features": len(FEATURE_COLUMNS),
        "feature_columns": FEATURE_COLUMNS,
        "target_column": TARGET_COLUMN,
        "split_column": "step",
        "fraud_records": int(
            df[TARGET_COLUMN].sum()
        ),
        "fraud_rate_percent": float(
            df[TARGET_COLUMN].mean() * 100
        ),
        "excluded_columns": sorted(
            forbidden_columns
        ),
        "missing_values": int(
            df.isna().sum().sum()
        ),
        "output_file": OUTPUT_PATH.name
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with REPORT_PATH.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(report, file, indent=4)

    print("\n" + "=" * 70)
    print("FEATURE ENGINEERING SUMMARY")
    print("=" * 70)

    print(f"Total records: {len(df):,}")
    print(f"Model features: {len(FEATURE_COLUMNS)}")
    print(f"Total columns: {len(df.columns)}")

    print(
        f"Fraud records: "
        f"{df[TARGET_COLUMN].sum():,}"
    )

    print(f"Dataset saved: {OUTPUT_PATH}")
    print(f"Report saved: {REPORT_PATH}")

    print("\nFirst five engineered records:")
    print(df.head().to_string())

    print("\n" + "=" * 70)
    print("FEATURE ENGINEERING COMPLETED SUCCESSFULLY")
    print("=" * 70)


if __name__ == "__main__":
    feature_engineering()
