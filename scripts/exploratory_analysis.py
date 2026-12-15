
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import numpy as np


BASE_DIR = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    BASE_DIR / "data" / "processed"
    / "paysim_cleaned.parquet"
)

OUTPUT_DIR = BASE_DIR / "reports" / "eda"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid")

COLORS = ["#2563EB", "#DC2626"]


def save_chart(filename):

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / filename,
        dpi=200,
        bbox_inches="tight"
    )

    plt.close()

    print(f"[SAVED] {filename}")


def exploratory_analysis():

    print("=" * 70)
    print("FINGUARD 360 - EXPLORATORY DATA ANALYSIS")
    print("=" * 70)

    print("\n[1] Loading dataset")

    df = pd.read_parquet(
        DATASET_PATH,
        columns=[
            "step",
            "transaction_type",
            "amount",
            "is_fraud"
        ]
    )

    print(f"Total records: {len(df):,}")

    # Chart 1: Fraud distribution

    print("\n[2] Fraud distribution")

    counts = df["is_fraud"].value_counts().reindex(
        [0, 1], fill_value=0
    )

    plt.figure(figsize=(8, 5))

    plt.bar(
        ["Legitimate", "Fraudulent"],
        counts.values,
        color=COLORS
    )

    plt.yscale("log")
    plt.title("Financial Fraud Distribution")
    plt.ylabel("Transactions (Log Scale)")

    save_chart("01_fraud_distribution.png")

    # Chart 2: Transaction categories

    print("\n[3] Transaction category analysis")

    type_counts = df["transaction_type"].value_counts()

    plt.figure(figsize=(10, 6))

    type_counts.plot(
        kind="bar",
        color="#2563EB"
    )

    plt.title("Transaction Volume by Category")
    plt.xlabel("Transaction Type")
    plt.ylabel("Total Transactions")
    plt.xticks(rotation=0)

    save_chart("02_transaction_categories.png")

    # Chart 3: Fraud rate by transaction type

    print("\n[4] Fraud rate by transaction type")

    fraud_rates = (
        df.groupby(
            "transaction_type",
            observed=True
        )["is_fraud"].mean() * 100
    ).sort_values(ascending=False)

    print(fraud_rates)

    plt.figure(figsize=(10, 6))

    fraud_rates.plot(
        kind="bar",
        color="#DC2626"
    )

    plt.title("Fraud Rate by Transaction Type")
    plt.xlabel("Transaction Type")
    plt.ylabel("Fraud Rate (%)")
    plt.xticks(rotation=0)

    save_chart("03_fraud_rate_by_type.png")

    # Chart 4: Transaction amount distribution

    print("\n[5] Transaction amount analysis")

    sample = df.sample(
        n=min(100000, len(df)),
        random_state=42
    )

    plt.figure(figsize=(10, 6))

    sns.histplot(
        np.log1p(sample["amount"]),
        bins=60,
        color="#2563EB"
    )

    plt.title("Transaction Amount Distribution")
    plt.xlabel("Log(1 + Transaction Amount)")
    plt.ylabel("Frequency")

    save_chart("04_amount_distribution.png")

    # Chart 5: Fraudulent transaction amounts

    print("\n[6] Fraudulent amount analysis")

    fraud = df[df["is_fraud"] == 1]

    plt.figure(figsize=(10, 6))

    sns.histplot(
        np.log1p(fraud["amount"]),
        bins=50,
        color="#DC2626"
    )

    plt.title("Fraudulent Transaction Amounts")
    plt.xlabel("Log(1 + Fraud Amount)")
    plt.ylabel("Frequency")

    save_chart("05_fraud_amount_distribution.png")

    # Chart 6: Fraud activity over time

    print("\n[7] Fraud activity over time")

    fraud_over_time = (
        df.groupby("step")["is_fraud"].sum()
    )

    plt.figure(figsize=(12, 6))

    fraud_over_time.plot(
        color="#DC2626",
        linewidth=1.5
    )

    plt.title("Fraudulent Transactions Over Time")
    plt.xlabel("Simulation Hour")
    plt.ylabel("Fraud Count")

    save_chart("06_fraud_over_time.png")

    # Chart 7: Financial exposure by category

    print("\n[8] Financial exposure analysis")

    exposure = fraud.groupby(
        "transaction_type",
        observed=True
    )["amount"].sum().sort_values(
        ascending=False
    )

    plt.figure(figsize=(10, 6))

    (exposure / 1_000_000).plot(
        kind="bar",
        color="#9333EA"
    )

    plt.title("Fraudulent Transaction Value by Category")
    plt.xlabel("Transaction Type")
    plt.ylabel("Transaction Value (Millions)")
    plt.xticks(rotation=0)

    save_chart("07_fraud_financial_exposure.png")

    # Generate analytical summary

    print("\n[9] Generating analytical summary")

    summary = df.groupby(
        "transaction_type",
        observed=True
    ).agg(
        total_transactions=("is_fraud", "size"),
        fraudulent_transactions=("is_fraud", "sum"),
        total_amount=("amount", "sum"),
        average_amount=("amount", "mean")
    )

    summary["fraud_rate_percent"] = (
        summary["fraudulent_transactions"]
        / summary["total_transactions"]
        * 100
    )

    summary.to_csv(
        OUTPUT_DIR / "transaction_analysis.csv"
    )

    print(summary.to_string())

    print("\n" + "=" * 70)
    print("FINANCIAL ANALYSIS SUMMARY")
    print("=" * 70)

    print(f"Total transactions: {len(df):,}")

    print(f"Fraud transactions: {len(fraud):,}")

    print(
        f"Fraud rate: "
        f"{df['is_fraud'].mean() * 100:.4f}%"
    )

    print(
        f"Total transaction value: "
        f"{df['amount'].sum():,.2f}"
    )

    print(
        f"Fraudulent transaction value: "
        f"{fraud['amount'].sum():,.2f}"
    )

    print(f"Reports saved to: {OUTPUT_DIR}")

    print("\n" + "=" * 70)
    print("EXPLORATORY DATA ANALYSIS COMPLETED SUCCESSFULLY")
    print("=" * 70)


if __name__ == "__main__":
    exploratory_analysis()
