from sqlalchemy import text


def get_ml_statistics(db, currency: str) -> dict:
    query = text("""
        WITH latest_assessments AS (
            SELECT DISTINCT ON (r.transaction_id)
                r.transaction_id,
                r.fraud_flag
            FROM risk_assessments r
            JOIN transactions t
                ON t.id = r.transaction_id
            WHERE t.currency = :currency
            ORDER BY
                r.transaction_id,
                r.created_at DESC,
                r.id DESC
        )
        SELECT
            COUNT(*) AS ml_assessed_transactions,
            COUNT(*) FILTER (
                WHERE fraud_flag IS TRUE
            ) AS ml_flagged_transactions,
            COUNT(*) FILTER (
                WHERE fraud_flag IS FALSE
            ) AS ml_non_flagged_transactions
        FROM latest_assessments
    """)

    result = dict(
        db.execute(
            query,
            {"currency": currency}
        ).mappings().one()
    )

    assessed = result["ml_assessed_transactions"]
    flagged = result["ml_flagged_transactions"]

    result["ml_flag_rate_percentage"] = (
        round(flagged / assessed * 100, 2)
        if assessed else None
    )

    return result
