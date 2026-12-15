
from pathlib import Path

import pandas as pd


DATASET_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "raw"
    / "paysim.csv"
)


def inspect_dataset():

    print("=" * 70)
    print("FINGUARD 360 - FINANCIAL DATASET INSPECTION")
    print("=" * 70)

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    print("\n[1] Loading dataset...")

    df = pd.read_csv(DATASET_PATH)

    print("[SUCCESS] Dataset loaded successfully")

    print("\n[2] Dataset dimensions")
    print(f"Total rows: {len(df):,}")
    print(f"Total columns: {len(df.columns)}")

    print("\n[3] Column names")
    print(df.columns.tolist())

    print("\n[4] First five transactions")
    print(df.head().to_string())

    print("\n[5] Dataset information")
    df.info()

    print("\n[6] Missing values")
    print(df.isnull().sum())

    print("\n[7] Duplicate records")
    print(f"Duplicates: {df.duplicated().sum():,}")

    print("\n[8] Transaction types")
    print(df["type"].value_counts())

    print("\n[9] Fraud distribution")
    print(df["isFraud"].value_counts())

    fraud_count = int(df["isFraud"].sum())
    fraud_rate = df["isFraud"].mean() * 100

    print(f"\nFraudulent transactions: {fraud_count:,}")
    print(f"Fraud rate: {fraud_rate:.4f}%")

    print("\n[10] Statistical summary")
    print(df.describe().to_string())

    print("\n" + "=" * 70)
    print("DATASET INSPECTION COMPLETED SUCCESSFULLY")
    print("=" * 70)


if __name__ == "__main__":
    inspect_dataset()
