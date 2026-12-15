
from pathlib import Path
from datetime import datetime, timezone

import json
import pandas as pd
import pyarrow.parquet as pq

from sqlalchemy import text
from backend.app.db.session import engine


BASE_DIR = Path(__file__).resolve().parents[1]

REPORTS_DIR = BASE_DIR / "reports"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
SPLITS_DIR = PROCESSED_DIR / "splits"

EXPECTED_ROWS = 6362620
EXPECTED_FRAUD = 8213

checks = []


def check(name, condition):

    passed = bool(condition)

    checks.append({
        "check": name,
        "passed": passed
    })

    status = "PASS" if passed else "FAIL"

    print(f"[{status}] {name}")


def verify_pipeline():

    print("=" * 70)
    print("FINGUARD 360 - END-TO-END PIPELINE VERIFICATION")
    print("=" * 70)

    print("\n[1] Verifying dataset files")

    required_files = [
        BASE_DIR / "data/raw/paysim.csv",
        PROCESSED_DIR / "paysim_cleaned.parquet",
        PROCESSED_DIR / "paysim_features.parquet",
        SPLITS_DIR / "train.parquet",
        SPLITS_DIR / "validation.parquet",
        SPLITS_DIR / "test.parquet"
    ]

    for path in required_files:
        check(f"File exists: {path.name}", path.is_file())

    print("\n[2] Verifying dataset dimensions")

    for filename, columns in [
        ("paysim_cleaned.parquet", 11),
        ("paysim_features.parquet", 14)
    ]:

        try:

            metadata = pq.ParquetFile(
                PROCESSED_DIR / filename
            ).metadata

            check(
                f"{filename}: record count",
                metadata.num_rows == EXPECTED_ROWS
            )

            check(
                f"{filename}: column count",
                metadata.num_columns == columns
            )

        except Exception as error:

            check(f"Readable dataset: {filename}", False)
            print(error)

    print("\n[3] Verifying chronological dataset splits")

    split_stats = {}

    for name in ["train", "validation", "test"]:

        try:

            df = pd.read_parquet(
                SPLITS_DIR / f"{name}.parquet",
                columns=["step", "is_fraud"]
            )

            check(f"{name}: non-empty dataset", not df.empty)

            check(
                f"{name}: both fraud classes present",
                set(df["is_fraud"].unique()) == {0, 1}
            )

            if not df.empty:

                split_stats[name] = {
                    "records": len(df),
                    "fraud_records": int(
                        df["is_fraud"].sum()
                    ),
                    "start_step": int(df["step"].min()),
                    "end_step": int(df["step"].max())
                }

            del df

        except Exception as error:

            check(f"Readable split: {name}", False)
            print(error)

    if len(split_stats) == 3:

        total_rows = sum(
            part["records"]
            for part in split_stats.values()
        )

        total_fraud = sum(
            part["fraud_records"]
            for part in split_stats.values()
        )

        check(
            "All split records preserved",
            total_rows == EXPECTED_ROWS
        )

        check(
            "All fraud records preserved",
            total_fraud == EXPECTED_FRAUD
        )

        check(
            "No chronological overlap",
            split_stats["train"]["end_step"]
            < split_stats["validation"]["start_step"]
            and
            split_stats["validation"]["end_step"]
            < split_stats["test"]["start_step"]
        )

    else:

        check("Complete dataset splits", False)

    print("\n[4] Verifying analytical reports")

    required_reports = [
        "data_quality_report.json",
        "feature_engineering_report.json",
        "dataset_split_report.json",
        "database_ingestion_report.json"
    ]

    reports = {}

    for filename in required_reports:

        try:

            with (REPORTS_DIR / filename).open(
                "r", encoding="utf-8"
            ) as file:

                reports[filename] = json.load(file)

            check(f"Valid JSON report: {filename}", True)

        except Exception as error:

            check(f"Valid JSON report: {filename}", False)
            print(error)

    quality = reports.get(
        "data_quality_report.json", {}
    )

    check(
        "Data quality validation passed",
        quality.get("status") == "PASSED"
        and quality.get("failed_checks") == 0
    )

    features = reports.get(
        "feature_engineering_report.json", {}
    )

    check(
        "Expected engineered features",
        features.get("total_features") == 12
    )

    split_report = reports.get(
        "dataset_split_report.json", {}
    )

    check(
        "Chronological splitting strategy",
        split_report.get("split_strategy")
        == "chronological"
    )

    check(
        "No premature resampling",
        split_report.get("resampling_applied") is False
    )

    print("\n[5] Verifying EDA artifacts")

    chart_files = [
        "01_fraud_distribution.png",
        "02_transaction_categories.png",
        "03_fraud_rate_by_type.png",
        "04_amount_distribution.png",
        "05_fraud_amount_distribution.png",
        "06_fraud_over_time.png",
        "07_fraud_financial_exposure.png"
    ]

    for filename in chart_files:

        path = REPORTS_DIR / "eda" / filename

        check(
            f"EDA chart: {filename}",
            path.is_file() and path.stat().st_size > 0
        )

    csv_path = (
        REPORTS_DIR / "eda" / "transaction_analysis.csv"
    )

    check(
        "Transaction analysis CSV",
        csv_path.is_file() and csv_path.stat().st_size > 0
    )

    print("\n[6] Verifying PostgreSQL database")

    database_stats = {}

    try:

        with engine.connect() as conn:

            conn.execute(text("SELECT 1"))

            check("PostgreSQL connection", True)

            result = conn.execute(text("""
                SELECT
                    COUNT(*) AS total_records,
                    COALESCE(SUM(is_fraud), 0)
                        AS fraud_records
                FROM historical_transactions
                WHERE dataset_source = 'PaySim'
            """)).mappings().one()

            database_stats = {
                "total_records": int(
                    result["total_records"]
                ),
                "fraud_records": int(
                    result["fraud_records"]
                )
            }

            check(
                "Historical records: 100,000",
                database_stats["total_records"] == 100000
            )

            check(
                "Historical fraud records: 129",
                database_stats["fraud_records"] == 129
            )

            operational_exists = conn.execute(text("""
                SELECT to_regclass('transactions')
                    IS NOT NULL
            """)).scalar()

            check(
                "Operational transactions table preserved",
                operational_exists
            )

    except Exception as error:

        check("Database verification", False)
        print(error)

    print("\n[7] Generating final verification report")

    passed = sum(item["passed"] for item in checks)
    failed = len(checks) - passed

    report = {
        "project": "FinGuard 360",
        "phase": "Data Engineering",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "total_checks": len(checks),
        "passed_checks": passed,
        "failed_checks": failed,
        "verification_score": round(
            passed / len(checks) * 100, 2
        ),
        "status": "PASSED" if failed == 0 else "FAILED",
        "dataset_splits": split_stats,
        "database": database_stats,
        "checks": checks
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    output_path = (
        REPORTS_DIR / "pipeline_verification_report.json"
    )

    with output_path.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(report, file, indent=4)

    print("\n" + "=" * 70)
    print("PIPELINE VERIFICATION SUMMARY")
    print("=" * 70)

    print(f"Total checks: {len(checks)}")
    print(f"Passed checks: {passed}")
    print(f"Failed checks: {failed}")

    print(
        f"Verification score: "
        f"{report['verification_score']:.2f}%"
    )

    print(f"Report saved: {output_path}")

    if failed:

        print("PIPELINE VERIFICATION FAILED")
        raise SystemExit(1)

    print("ALL PIPELINE CHECKS PASSED")
    print("DATA ENGINEERING PHASE COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    verify_pipeline()
