
from pathlib import Path
from datetime import datetime, timezone

import json
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_PATH = (
    BASE_DIR / "data" / "processed"
    / "paysim_features.parquet"
)

OUTPUT_DIR = (
    BASE_DIR / "data" / "processed" / "splits"
)

REPORT_PATH = (
    BASE_DIR / "reports"
    / "dataset_split_report.json"
)

TARGET = "is_fraud"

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


def split_dataset():

    print("=" * 70)
    print("FINGUARD 360 - DATASET SPLITTING")
    print("=" * 70)

    if not INPUT_PATH.exists():
        raise FileNotFoundError(INPUT_PATH)

    print("\n[1] Loading engineered dataset")

    df = pd.read_parquet(INPUT_PATH)

    total = len(df)

    print(f"Total records: {total:,}")

    expected_columns = {
        "step",
        TARGET,
        *FEATURE_COLUMNS
    }

    if set(df.columns) != expected_columns:
        raise ValueError("Unexpected dataset schema")

    if total != 6362620:
        raise ValueError("Unexpected record count")

    if df[TARGET].sum() != 8213:
        raise ValueError("Unexpected fraud count")

    if df.isna().any().any():
        raise ValueError("Missing values detected")

    print("\n[2] Analyzing class imbalance")

    legitimate = int((df[TARGET] == 0).sum())
    fraudulent = int((df[TARGET] == 1).sum())

    print(f"Legitimate records: {legitimate:,}")
    print(f"Fraudulent records: {fraudulent:,}")

    print(
        f"Imbalance ratio: "
        f"{legitimate / fraudulent:.2f}:1"
    )

    print("\n[3] Calculating chronological boundaries")

    hourly_counts = (
        df.groupby("step")
        .size()
        .sort_index()
    )

    cumulative = hourly_counts.cumsum()

    train_end = int(
        cumulative[cumulative >= total * 0.70].index[0]
    )

    validation_end = int(
        cumulative[cumulative >= total * 0.85].index[0]
    )

    print(f"Training ends at step: {train_end}")
    print(f"Validation ends at step: {validation_end}")

    print("\n[4] Creating dataset splits")

    train = df[
        df["step"] <= train_end
    ].copy()

    validation = df[
        (df["step"] > train_end)
        & (df["step"] <= validation_end)
    ].copy()

    test = df[
        df["step"] > validation_end
    ].copy()

    splits = {
        "train": train,
        "validation": validation,
        "test": test
    }

    print("\n[5] Validating dataset splits")

    if sum(len(part) for part in splits.values()) != total:
        raise ValueError("Record count mismatch")

    for name, part in splits.items():

        if part.empty:
            raise ValueError(f"{name} dataset is empty")

        if part[TARGET].nunique() != 2:
            raise ValueError(
                f"{name} does not contain both classes"
            )

    if not (
        train["step"].max()
        < validation["step"].min()
    ):
        raise ValueError("Training time overlap")

    if not (
        validation["step"].max()
        < test["step"].min()
    ):
        raise ValueError("Testing time overlap")

    print("[PASS] All records preserved")
    print("[PASS] Both classes present in every split")
    print("[PASS] No chronological overlap")

    print("\n[6] Calculating training class weight")

    train_negative = int(
        (train[TARGET] == 0).sum()
    )

    train_positive = int(
        (train[TARGET] == 1).sum()
    )

    scale_pos_weight = (
        train_negative / train_positive
    )

    print(
        f"XGBoost scale_pos_weight: "
        f"{scale_pos_weight:.4f}"
    )

    print("\n[7] Saving dataset splits")

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    split_statistics = {}

    for name, part in splits.items():

        output_path = (
            OUTPUT_DIR / f"{name}.parquet"
        )

        part.to_parquet(
            output_path,
            index=False,
            compression="snappy"
        )

        fraud_count = int(part[TARGET].sum())

        split_statistics[name] = {
            "records": len(part),
            "percentage": round(
                len(part) / total * 100, 4
            ),
            "fraudulent_records": fraud_count,
            "legitimate_records": (
                len(part) - fraud_count
            ),
            "fraud_rate_percent": round(
                fraud_count / len(part) * 100, 4
            ),
            "start_step": int(part["step"].min()),
            "end_step": int(part["step"].max()),
            "file": output_path.name
        }

        print(f"[SAVED] {output_path.name}")

    print("\n[8] Generating split report")

    report = {
        "project": "FinGuard 360",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "split_strategy": "chronological",
        "total_records": total,
        "total_features": len(FEATURE_COLUMNS),
        "feature_columns": FEATURE_COLUMNS,
        "target_column": TARGET,
        "scale_pos_weight": scale_pos_weight,
        "resampling_applied": False,
        "splits": split_statistics
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with REPORT_PATH.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(report, file, indent=4)

    print("\n" + "=" * 70)
    print("DATASET SPLITTING SUMMARY")
    print("=" * 70)

    for name, stats in split_statistics.items():

        print(f"\n{name.upper()} DATASET")

        print(f"Records: {stats['records']:,}")

        print(
            f"Percentage: "
            f"{stats['percentage']:.2f}%"
        )

        print(
            f"Fraud records: "
            f"{stats['fraudulent_records']:,}"
        )

        print(
            f"Fraud rate: "
            f"{stats['fraud_rate_percent']:.4f}%"
        )

        print(
            f"Step range: "
            f"{stats['start_step']} - "
            f"{stats['end_step']}"
        )

    print(f"\nReport saved: {REPORT_PATH}")

    print("\n" + "=" * 70)
    print("DATASET SPLITTING COMPLETED SUCCESSFULLY")
    print("=" * 70)


if __name__ == "__main__":
    split_dataset()
