
from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

RAW_PATH = BASE_DIR / "data" / "raw" / "paysim.csv"

OUTPUT_PATH = (
    BASE_DIR / "data" / "processed" / "paysim_cleaned.parquet"
)


COLUMN_MAPPING = {
    "step": "step",
    "type": "transaction_type",
    "amount": "amount",
    "nameOrig": "sender_account",
    "oldbalanceOrg": "sender_old_balance",
    "newbalanceOrig": "sender_new_balance",
    "nameDest": "receiver_account",
    "oldbalanceDest": "receiver_old_balance",
    "newbalanceDest": "receiver_new_balance",
    "isFraud": "is_fraud",
    "isFlaggedFraud": "is_flagged_fraud"
}


def preprocess_dataset():

    print("=" * 70)
    print("FINGUARD 360 - DATA PREPROCESSING")
    print("=" * 70)

    if not RAW_PATH.exists():
        raise FileNotFoundError(RAW_PATH)

    print("\n[1] Loading raw dataset")

    df = pd.read_csv(RAW_PATH)

    original_rows = len(df)

    print(f"Original records: {original_rows:,}")

    print("\n[2] Standardizing column names")

    df.rename(columns=COLUMN_MAPPING, inplace=True)

    print("\n[3] Checking missing values")

    missing_values = int(df.isna().sum().sum())

    print(f"Missing values: {missing_values:,}")

    if missing_values:
        raise ValueError("Dataset contains missing values")

    print("\n[4] Removing duplicate records")

    df.drop_duplicates(inplace=True)

    print(f"Duplicates removed: {original_rows - len(df):,}")

    print("\n[5] Validating financial values")

    financial_columns = [
        "amount",
        "sender_old_balance",
        "sender_new_balance",
        "receiver_old_balance",
        "receiver_new_balance"
    ]

    for column in financial_columns:

        if not np.isfinite(df[column]).all():
            raise ValueError(
                f"Non-finite values detected in {column}"
            )

        if (df[column] < 0).any():
            raise ValueError(
                f"Negative values detected in {column}"
            )

    print("[PASS] Financial values validated")

    zero_amount = int((df["amount"] == 0).sum())

    print(f"Zero-amount transactions: {zero_amount:,}")
    print("Zero-amount records retained for analysis")

    print("\n[6] Validating transaction categories")

    allowed_types = {
        "PAYMENT",
        "TRANSFER",
        "CASH_OUT",
        "CASH_IN",
        "DEBIT"
    }

    if not df["transaction_type"].isin(allowed_types).all():
        raise ValueError("Unknown transaction category")

    print("[PASS] Transaction categories validated")

    print("\n[7] Validating fraud labels")

    for column in ["is_fraud", "is_flagged_fraud"]:

        if not df[column].isin([0, 1]).all():
            raise ValueError(f"Invalid labels in {column}")

    print("[PASS] Fraud labels validated")

    print("\n[8] Optimizing data types")

    df["step"] = df["step"].astype("int16")

    df["transaction_type"] = (
        df["transaction_type"].astype("category")
    )

    df["is_fraud"] = df["is_fraud"].astype("int8")

    df["is_flagged_fraud"] = (
        df["is_flagged_fraud"].astype("int8")
    )

    print("\n[9] Saving cleaned dataset")

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_parquet(
        OUTPUT_PATH,
        index=False,
        compression="snappy"
    )

    print(f"Saved to: {OUTPUT_PATH}")

    print("\n[10] Final dataset summary")

    print(f"Total records: {len(df):,}")
    print(f"Total columns: {len(df.columns)}")
    print(f"Fraud records: {df['is_fraud'].sum():,}")

    print(
        f"Fraud rate: {df['is_fraud'].mean() * 100:.4f}%"
    )

    print(
        f"File size: "
        f"{OUTPUT_PATH.stat().st_size / (1024 ** 2):.2f} MB"
    )

    print("\n" + "=" * 70)
    print("DATA PREPROCESSING COMPLETED SUCCESSFULLY")
    print("=" * 70)


if __name__ == "__main__":
    preprocess_dataset()
