import json

from decimal import Decimal
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from backend.app.ml.predictor import predict_fraud


class RiskService:

    @staticmethod
    def assess_transaction(db, request):

        try:

            transaction = db.execute(
                text("""
                    SELECT id, amount, currency, status
                    FROM transactions
                    WHERE id = :id
                    FOR UPDATE
                """),
                {"id": request.transaction_id}
            ).mappings().first()

            if transaction is None:
                raise LookupError("Transaction not found")

            inputs = request.model_dump(
                exclude={"transaction_id"}
            )

            inputs["amount"] = float(
                transaction["amount"]
            )

            prediction = predict_fraud(**inputs)

            assessment_id = uuid4()

            assessment = {
                "id": assessment_id,
                "transaction_id": request.transaction_id,
                "model_score": prediction["model_score"],
                "risk_score": prediction["risk_score"],
                "risk_level": prediction["risk_level"],
                "fraud_flag": prediction["is_fraud"],
                "decision_threshold": prediction[
                    "decision_threshold"
                ],
                "model_name": prediction["model_name"],
                "model_version": prediction["model_version"],
                "input_snapshot": json.dumps(inputs)
            }

            db.execute(
                text("""
                    INSERT INTO risk_assessments (
                        id, transaction_id, model_score,
                        risk_score, risk_level, fraud_flag,
                        decision_threshold, model_name,
                        model_version, input_snapshot
                    )
                    VALUES (
                        :id, :transaction_id, :model_score,
                        :risk_score, :risk_level, :fraud_flag,
                        :decision_threshold, :model_name,
                        :model_version,
                        CAST(:input_snapshot AS JSONB)
                    )
                """),
                assessment
            )

            alert_id = None

            if prediction["is_fraud"]:

                alert_id = uuid4()

                db.execute(
                    text("""
                        INSERT INTO fraud_alerts (
                            id, assessment_id,
                            transaction_id, severity,
                            status, description
                        )
                        VALUES (
                            :id, :assessment_id,
                            :transaction_id, 'HIGH',
                            'OPEN', :description
                        )
                    """),
                    {
                        "id": alert_id,
                        "assessment_id": assessment_id,
                        "transaction_id": request.transaction_id,
                        "description": (
                            "Synthetic fraud model flagged "
                            "transaction for manual review"
                        )
                    }
                )

            db.commit()

            return {
                "assessment_id": assessment_id,
                "transaction_id": request.transaction_id,
                "alert_id": alert_id,
                "alert_generated": alert_id is not None,
                "prediction": prediction,
                "requires_manual_review": prediction[
                    "is_fraud"
                ]
            }

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def list_assessments(db, page=1, page_size=20):

        total = db.execute(
            text("SELECT COUNT(*) FROM risk_assessments")
        ).scalar_one()

        rows = db.execute(
            text("""
                SELECT *
                FROM risk_assessments
                ORDER BY created_at DESC, id DESC
                LIMIT :limit OFFSET :offset
            """),
            {
                "limit": page_size,
                "offset": (page - 1) * page_size
            }
        ).mappings().all()

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "assessments": [dict(row) for row in rows]
        }

    @staticmethod
    def list_alerts(
        db, status=None, page=1, page_size=20
    ):

        condition = ""

        params = {
            "limit": page_size,
            "offset": (page - 1) * page_size
        }

        if status:
            condition = "WHERE status = :status"
            params["status"] = status

        total = db.execute(
            text(
                f"SELECT COUNT(*) FROM fraud_alerts "
                f"{condition}"
            ),
            params
        ).scalar_one()

        rows = db.execute(
            text(f"""
                SELECT *
                FROM fraud_alerts
                {condition}
                ORDER BY created_at DESC, id DESC
                LIMIT :limit OFFSET :offset
            """),
            params
        ).mappings().all()

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "alerts": [dict(row) for row in rows]
        }

    @staticmethod
    def update_alert(db, alert_id, request):

        transitions = {
            "OPEN": {
                "INVESTIGATING", "FALSE_POSITIVE"
            },
            "INVESTIGATING": {
                "RESOLVED", "FALSE_POSITIVE"
            },
            "RESOLVED": set(),
            "FALSE_POSITIVE": set()
        }

        try:

            alert = db.execute(
                text("""
                    SELECT *
                    FROM fraud_alerts
                    WHERE id = :id
                    FOR UPDATE
                """),
                {"id": alert_id}
            ).mappings().first()

            if alert is None:
                raise LookupError("Alert not found")

            current_status = alert["status"]
            new_status = request.status

            if current_status in {
                "RESOLVED", "FALSE_POSITIVE"
            }:
                raise ValueError(
                    "Closed alerts cannot be modified"
                )

            if (
                new_status != current_status
                and new_status not in transitions[
                    current_status
                ]
            ):
                raise ValueError(
                    f"Invalid transition: "
                    f"{current_status} -> {new_status}"
                )

            if new_status in {
                "RESOLVED", "FALSE_POSITIVE"
            }:
                if not (
                    request.resolution_notes
                    and request.resolution_notes.strip()
                ):
                    raise ValueError(
                        "Resolution notes are required"
                    )

            result = db.execute(
                text("""
                    UPDATE fraud_alerts
                    SET status = :status,
                        assigned_to = COALESCE(
                            :assigned_to, assigned_to
                        ),
                        resolution_notes = COALESCE(
                            :resolution_notes,
                            resolution_notes
                        ),
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = :id
                    RETURNING *
                """),
                {
                    "id": alert_id,
                    "status": new_status,
                    "assigned_to": request.assigned_to,
                    "resolution_notes": (
                        request.resolution_notes
                    )
                }
            ).mappings().one()

            db.commit()

            return dict(result)

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def reconcile_transaction(db, request):

        try:

            transaction = db.execute(
                text("""
                    SELECT id, amount, currency, status
                    FROM transactions
                    WHERE id = :id
                    FOR UPDATE
                """),
                {"id": request.transaction_id}
            ).mappings().first()

            if transaction is None:
                raise LookupError("Transaction not found")

            if transaction["status"] != "completed":
                raise ValueError(
                    "Only completed transactions "
                    "can be reconciled"
                )

            if transaction["currency"] != request.currency:
                raise ValueError("Currency mismatch")

            expected = Decimal(
                str(transaction["amount"])
            )

            settled = request.settled_amount
            difference = settled - expected

            status = (
                "MATCHED"
                if difference == Decimal("0.00")
                else "MISMATCHED"
            )

            record = {
                "id": uuid4(),
                "transaction_id": request.transaction_id,
                "external_reference": (
                    request.external_reference
                ),
                "expected_amount": expected,
                "settled_amount": settled,
                "difference": difference,
                "currency": request.currency,
                "status": status,
                "notes": request.notes
            }

            result = db.execute(
                text("""
                    INSERT INTO reconciliation_records (
                        id, transaction_id,
                        external_reference,
                        expected_amount, settled_amount,
                        difference, currency, status, notes
                    )
                    VALUES (
                        :id, :transaction_id,
                        :external_reference,
                        :expected_amount, :settled_amount,
                        :difference, :currency, :status,
                        :notes
                    )
                    RETURNING *
                """),
                record
            ).mappings().one()

            db.commit()

            return dict(result)

        except IntegrityError as error:

            db.rollback()

            raise ValueError(
                "Duplicate external reference "
                "or database constraint violation"
            ) from error

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def list_reconciliations(
        db, page=1, page_size=20
    ):

        total = db.execute(
            text("""
                SELECT COUNT(*)
                FROM reconciliation_records
            """)
        ).scalar_one()

        rows = db.execute(
            text("""
                SELECT *
                FROM reconciliation_records
                ORDER BY created_at DESC, id DESC
                LIMIT :limit OFFSET :offset
            """),
            {
                "limit": page_size,
                "offset": (page - 1) * page_size
            }
        ).mappings().all()

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "records": [dict(row) for row in rows]
        }

    @staticmethod
    def get_analytics(db, currency="INR"):

        params = {"currency": currency}

        transaction_stats = db.execute(
            text("""
                SELECT
                    COUNT(*) AS total_transactions,
                    COALESCE(SUM(amount), 0)
                        AS total_transaction_value,
                    COUNT(*) FILTER (
                        WHERE status = 'completed'
                    ) AS completed_transactions
                FROM transactions
                WHERE currency = :currency
            """),
            params
        ).mappings().one()

        risk_stats = db.execute(
            text("""
                WITH latest AS (
                    SELECT DISTINCT ON (transaction_id)
                        transaction_id,
                        risk_score,
                        fraud_flag
                    FROM risk_assessments
                    ORDER BY transaction_id,
                        created_at DESC, id DESC
                )
                SELECT
                    COUNT(*) AS assessed_transactions,
                    COUNT(*) FILTER (
                        WHERE latest.fraud_flag
                    ) AS flagged_transactions,
                    COALESCE(
                        AVG(latest.risk_score), 0
                    ) AS average_risk_score,
                    COALESCE(
                        SUM(t.amount) FILTER (
                            WHERE latest.fraud_flag
                        ), 0
                    ) AS flagged_transaction_value
                FROM latest
                JOIN transactions t
                    ON t.id = latest.transaction_id
                WHERE t.currency = :currency
            """),
            params
        ).mappings().one()

        alert_stats = db.execute(
            text("""
                SELECT
                    COUNT(*) AS total_alerts,
                    COUNT(*) FILTER (
                        WHERE a.status = 'OPEN'
                    ) AS open_alerts,
                    COUNT(*) FILTER (
                        WHERE a.status = 'INVESTIGATING'
                    ) AS investigating_alerts,
                    COUNT(*) FILTER (
                        WHERE a.status = 'RESOLVED'
                    ) AS resolved_alerts,
                    COUNT(*) FILTER (
                        WHERE a.status = 'FALSE_POSITIVE'
                    ) AS false_positive_alerts
                FROM fraud_alerts a
                JOIN transactions t
                    ON t.id = a.transaction_id
                WHERE t.currency = :currency
            """),
            params
        ).mappings().one()

        reconciliation_stats = db.execute(
            text("""
                SELECT
                    COUNT(*) AS total_reconciliations,
                    COUNT(*) FILTER (
                        WHERE status = 'MATCHED'
                    ) AS matched_records,
                    COUNT(*) FILTER (
                        WHERE status = 'MISMATCHED'
                    ) AS mismatched_records,
                    COALESCE(
                        SUM(ABS(difference)), 0
                    ) AS total_absolute_discrepancy
                FROM reconciliation_records
                WHERE currency = :currency
            """),
            params
        ).mappings().one()

        assessed = risk_stats["assessed_transactions"]
        flagged = risk_stats["flagged_transactions"]

        return {
            "currency": currency,
            "transactions": dict(transaction_stats),
            "risk": {
                **dict(risk_stats),
                "flagged_rate_percent": round(
                    flagged / assessed * 100, 4
                ) if assessed else 0.0
            },
            "alerts": dict(alert_stats),
            "reconciliation": dict(
                reconciliation_stats
            ),
            "synthetic_risk_model": True
        }