
from pathlib import Path
from datetime import datetime, timezone

import json
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    BASE_DIR / "data" / "processed"
    / "paysim_cleaned.parquet"
)

REPORT_PATH = (
    BASE_DIR / "reports" / "data_quality_report.json"
)

EXPECTED_COLUMNS = {
    "step",
    "transaction_type",
    "amount",
    "sender_account",
    "sender_old_balance",
    "sender_new_balance",
    "receiver_account",
    "receiver_old_balance",
    "receiver_new_balance",
    "is_fraud",
    "is_flagged_fraud"
}

ALLOWED_TYPES = {
    "PAYMENT",
    "TRANSFER",
    "CASH_OUT",
    "CASH_IN",
    "DEBIT"
}


def validate_dataset():

    print("=" * 70)
    print("FINGUARD 360 - DATA QUALITY VALIDATION")
    print("=" * 70)

    if not DATASET_PATH.exists():
        raise FileNotFoundError(DATASET_PATH)

    df = pd.read_parquet(DATASET_PATH)

    checks = []

    def check(name, condition):

        passed = bool(condition)

        checks.append({
            "check": name,
            "passed": passed
        })

        status = "PASS" if passed else "FAIL"

        print(f"[{status}] {name}")

    check(
        "Dataset is not empty",
        len(df) > 0
    )

    schema_valid = set(df.columns) == EXPECTED_COLUMNS

    check(
        "Dataset schema matches expected columns",
        schema_valid
    )

    check(
        "Expected transaction count",
        len(df) == 6362620
    )

    check(
        "No missing values",
        not df.isna().any().any()
    )

    check(
        "No duplicate records",
        not df.duplicated().any()
    )

    if schema_valid:

        check(
            "Valid transaction categories",
            df["transaction_type"].isin(
                ALLOWED_TYPES
            ).all()
        )

        check(
            "Valid simulation time range",
            df["step"].between(1, 743).all()
        )

        financial_columns = [
            "amount",
            "sender_old_balance",
            "sender_new_balance",
            "receiver_old_balance",
            "receiver_new_balance"
        ]

        for column in financial_columns:

            check(
                f"Finite values: {column}",
                np.isfinite(df[column]).all()
            )

            check(
                f"Non-negative values: {column}",
                (df[column] >= 0).all()
            )

        check(
            "Valid fraud labels",
            df["is_fraud"].isin([0, 1]).all()
        )

        check(
            "Valid flagged fraud labels",
            df["is_flagged_fraud"].isin([0, 1]).all()
        )

        check(
            "Expected fraudulent transaction count",
            df["is_fraud"].sum() == 8213
        )

        check(
            "Sender accounts are populated",
            df["sender_account"].str.strip().ne("").all()
        )

        check(
            "Receiver accounts are populated",
            df["receiver_account"].str.strip().ne("").all()
        )

    passed = sum(item["passed"] for item in checks)

    failed = len(checks) - passed

    quality_score = passed / len(checks) * 100

    report = {
        "project": "FinGuard 360",
        "dataset": DATASET_PATH.name,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "total_records": len(df),
        "total_columns": len(df.columns),
        "total_checks": len(checks),
        "passed_checks": passed,
        "failed_checks": failed,
        "quality_score": round(quality_score, 2),
        "status": "PASSED" if failed == 0 else "FAILED",
        "checks": checks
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
    print("DATA QUALITY SUMMARY")
    print("=" * 70)

    print(f"Total records: {len(df):,}")
    print(f"Total checks: {len(checks)}")
    print(f"Passed checks: {passed}")
    print(f"Failed checks: {failed}")
    print(f"Quality score: {quality_score:.2f}%")
    print(f"Report saved: {REPORT_PATH}")

    if failed:
        raise SystemExit("DATA QUALITY VALIDATION FAILED")

    print("ALL DATA QUALITY CHECKS PASSED")
    print("=" * 70)


if __name__ == "__main__":
    validate_dataset()
