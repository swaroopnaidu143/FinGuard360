
from pathlib import Path
from datetime import datetime, timezone

import json
import pandas as pd

from sqlalchemy import text

from backend.app.db.session import engine


BASE_DIR = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    BASE_DIR / "data" / "processed"
    / "paysim_cleaned.parquet"
)

REPORT_PATH = (
    BASE_DIR / "reports"
    / "database_ingestion_report.json"
)

SAMPLE_SIZE = 100_000
RANDOM_STATE = 42
BATCH_SIZE = 5000

TABLE_NAME = "historical_transactions"


def ingest_dataset():

    print("=" * 70)
    print("FINGUARD 360 - POSTGRESQL DATA INGESTION")
    print("=" * 70)

    if not DATASET_PATH.exists():
        raise FileNotFoundError(DATASET_PATH)

    print("\n[1] Loading cleaned financial dataset")

    df = pd.read_parquet(DATASET_PATH)

    print(f"Available records: {len(df):,}")

    print("\n[2] Creating representative sample")

    sample_size = min(SAMPLE_SIZE, len(df))

    fraud = df[df["is_fraud"] == 1]

    legitimate = df[df["is_fraud"] == 0]

    fraud_size = round(
        sample_size * len(fraud) / len(df)
    )

    legitimate_size = sample_size - fraud_size

    sample = pd.concat([
        fraud.sample(
            n=fraud_size,
            random_state=RANDOM_STATE
        ),
        legitimate.sample(
            n=legitimate_size,
            random_state=RANDOM_STATE
        )
    ])

    sample = sample.sort_values(
        ["step", "sender_account"]
    ).reset_index(drop=True)

    sample["transaction_type"] = (
        sample["transaction_type"].astype(str)
    )

    sample["dataset_source"] = "PaySim"

    print(f"Selected records: {len(sample):,}")
    print(f"Fraud records: {sample['is_fraud'].sum():,}")

    del df, fraud, legitimate

    print("\n[3] Connecting to PostgreSQL")

    with engine.begin() as conn:

        conn.execute(text("SELECT 1"))

        print("[PASS] Database connection successful")

        print("\n[4] Creating historical transaction table")

        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS
            historical_transactions (

                id BIGINT GENERATED ALWAYS AS IDENTITY
                    PRIMARY KEY,

                step SMALLINT NOT NULL,

                transaction_type VARCHAR(20) NOT NULL,

                amount NUMERIC(20, 2) NOT NULL
                    CHECK (amount >= 0),

                sender_account VARCHAR(50) NOT NULL,

                sender_old_balance NUMERIC(20, 2)
                    NOT NULL CHECK (sender_old_balance >= 0),

                sender_new_balance NUMERIC(20, 2)
                    NOT NULL CHECK (sender_new_balance >= 0),

                receiver_account VARCHAR(50) NOT NULL,

                receiver_old_balance NUMERIC(20, 2)
                    NOT NULL CHECK (receiver_old_balance >= 0),

                receiver_new_balance NUMERIC(20, 2)
                    NOT NULL CHECK (receiver_new_balance >= 0),

                is_fraud SMALLINT NOT NULL
                    CHECK (is_fraud IN (0, 1)),

                is_flagged_fraud SMALLINT NOT NULL
                    CHECK (is_flagged_fraud IN (0, 1)),

                dataset_source VARCHAR(50) NOT NULL,

                ingested_at TIMESTAMPTZ
                    DEFAULT CURRENT_TIMESTAMP
            )
        """))

        print("[PASS] Historical table available")

        print("\n[5] Refreshing historical sample")

        conn.execute(text("""
            DELETE FROM historical_transactions
            WHERE dataset_source = 'PaySim'
        """))

        print("\n[6] Inserting transactions in batches")

        for start in range(0, len(sample), BATCH_SIZE):

            batch = sample.iloc[
                start:start + BATCH_SIZE
            ]

            batch.to_sql(
                TABLE_NAME,
                con=conn,
                if_exists="append",
                index=False,
                chunksize=1000,
                method="multi"
            )

            completed = min(
                start + BATCH_SIZE,
                len(sample)
            )

            print(
                f"[INGESTED] "
                f"{completed:,}/{len(sample):,}"
            )

        print("\n[7] Creating database indexes")

        indexes = [
            """
            CREATE INDEX IF NOT EXISTS
            idx_historical_step
            ON historical_transactions(step)
            """,
            """
            CREATE INDEX IF NOT EXISTS
            idx_historical_type
            ON historical_transactions(transaction_type)
            """,
            """
            CREATE INDEX IF NOT EXISTS
            idx_historical_fraud
            ON historical_transactions(is_fraud)
            """,
            """
            CREATE INDEX IF NOT EXISTS
            idx_historical_sender
            ON historical_transactions(sender_account)
            """,
            """
            CREATE INDEX IF NOT EXISTS
            idx_historical_receiver
            ON historical_transactions(receiver_account)
            """
        ]

        for statement in indexes:

            conn.execute(text(statement))

        print("[PASS] Database indexes created")

        print("\n[8] Verifying ingested records")

        result = conn.execute(text("""
            SELECT
                COUNT(*) AS total_records,
                COALESCE(SUM(is_fraud), 0) AS fraud_records,
                COALESCE(SUM(amount), 0) AS total_amount
            FROM historical_transactions
            WHERE dataset_source = 'PaySim'
        """)).mappings().one()

        total_records = int(result["total_records"])
        fraud_records = int(result["fraud_records"])
        total_amount = str(result["total_amount"])

        if total_records != len(sample):
            raise ValueError("Database record count mismatch")

        if fraud_records != int(sample["is_fraud"].sum()):
            raise ValueError("Database fraud count mismatch")

        print("[PASS] Database record count verified")
        print("[PASS] Database fraud count verified")

    print("\n[9] Generating ingestion report")

    report = {
        "project": "FinGuard 360",
        "database": "PostgreSQL",
        "table": TABLE_NAME,
        "dataset_source": "PaySim",
        "synthetic_data": True,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "total_ingested": total_records,
        "fraudulent_records": fraud_records,
        "legitimate_records": (
            total_records - fraud_records
        ),
        "fraud_rate_percent": round(
            fraud_records / total_records * 100,
            4
        ),
        "total_transaction_value": total_amount,
        "sampling_strategy": "stratified",
        "random_state": RANDOM_STATE,
        "batch_size": BATCH_SIZE,
        "status": "SUCCESS"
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
    print("DATABASE INGESTION SUMMARY")
    print("=" * 70)

    print(f"Database table: {TABLE_NAME}")
    print(f"Total records: {total_records:,}")
    print(f"Fraud records: {fraud_records:,}")

    print(
        f"Legitimate records: "
        f"{total_records - fraud_records:,}"
    )

    print(
        f"Fraud rate: "
        f"{fraud_records / total_records * 100:.4f}%"
    )

    print(f"Report saved: {REPORT_PATH}")

    print("\n" + "=" * 70)
    print("DATABASE INGESTION COMPLETED SUCCESSFULLY")
    print("=" * 70)


if __name__ == "__main__":
    ingest_dataset()
