
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select, func, case
from sqlalchemy.orm import Session

from backend.app.models.transaction import Transaction
from backend.app.schemas.transaction import (
    TransactionCreate,
    TransactionStatus
)


class TransactionService:

    ALLOWED_TRANSITIONS = {
        "pending": {"completed", "failed"},
        "completed": {"reversed"},
        "failed": set(),
        "reversed": set()
    }

    @staticmethod
    def create_transaction(
        db: Session,
        data: TransactionCreate
    ) -> Transaction:

        transaction = Transaction(
            **data.model_dump(mode="python")
        )

        try:
            db.add(transaction)
            db.commit()
            db.refresh(transaction)

            return transaction

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_transaction(
        db: Session,
        transaction_id: UUID
    ) -> Transaction | None:

        return db.get(Transaction, transaction_id)

    @staticmethod
    def list_transactions(
        db: Session,
        page: int = 1,
        page_size: int = 20,
        account_id: str | None = None,
        status: str | None = None,
        currency: str | None = None,
        transaction_type: str | None = None,
        min_amount: Decimal | None = None,
        max_amount: Decimal | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        sort_by: str = "transaction_timestamp",
        sort_order: str = "desc"
    ):

        filters = []

        if account_id is not None:
            filters.append(
                Transaction.account_id == account_id
            )

        if status is not None:
            filters.append(Transaction.status == status)

        if currency is not None:
            filters.append(
                Transaction.currency == currency.upper()
            )

        if transaction_type is not None:
            filters.append(
                Transaction.transaction_type == transaction_type
            )

        if min_amount is not None:
            filters.append(
                Transaction.amount >= min_amount
            )

        if max_amount is not None:
            filters.append(
                Transaction.amount <= max_amount
            )

        if start_date is not None:
            filters.append(
                Transaction.transaction_timestamp >= start_date
            )

        if end_date is not None:
            filters.append(
                Transaction.transaction_timestamp <= end_date
            )

        count_query = (
            select(func.count())
            .select_from(Transaction)
            .where(*filters)
        )

        total = db.scalar(count_query) or 0

        allowed_sort_columns = {
            "amount": Transaction.amount,
            "created_at": Transaction.created_at,
            "transaction_timestamp":
                Transaction.transaction_timestamp
        }

        sort_column = allowed_sort_columns[sort_by]

        ordering = (
            sort_column.asc()
            if sort_order == "asc"
            else sort_column.desc()
        )

        offset = (page - 1) * page_size

        query = (
            select(Transaction)
            .where(*filters)
            .order_by(ordering, Transaction.id.asc())
            .offset(offset)
            .limit(page_size)
        )

        transactions = db.scalars(query).all()

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "transactions": transactions
        }

    @staticmethod
    def update_status(
        db: Session,
        transaction_id: UUID,
        new_status: TransactionStatus
    ) -> Transaction | None:

        query = (
            select(Transaction)
            .where(Transaction.id == transaction_id)
            .with_for_update()
        )

        try:
            transaction = db.scalar(query)

            if transaction is None:
                db.rollback()
                return None

            current_status = transaction.status
            requested_status = new_status.value

            if current_status != requested_status:

                allowed = (
                    TransactionService.ALLOWED_TRANSITIONS
                    .get(current_status, set())
                )

                if requested_status not in allowed:
                    raise ValueError(
                        f"Cannot change status from "
                        f"{current_status} to {requested_status}"
                    )

                transaction.status = requested_status

            db.commit()
            db.refresh(transaction)

            return transaction

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_statistics(
        db: Session,
        currency: str = "INR"
    ):

        query = select(
            func.count(Transaction.id).label("total"),

            func.coalesce(
                func.sum(Transaction.amount), 0
            ).label("total_amount"),

            func.coalesce(
                func.avg(Transaction.amount), 0
            ).label("average_amount"),

            func.coalesce(
                func.max(Transaction.amount), 0
            ).label("maximum_amount"),

            func.coalesce(
                func.min(Transaction.amount), 0
            ).label("minimum_amount"),

            func.count(
                case(
                    (Transaction.status == "completed", 1)
                )
            ).label("completed"),

            func.count(
                case(
                    (Transaction.status == "pending", 1)
                )
            ).label("pending"),

            func.count(
                case(
                    (Transaction.status == "failed", 1)
                )
            ).label("failed"),

            func.count(
                case(
                    (Transaction.status == "reversed", 1)
                )
            ).label("reversed"),

            func.count(
                case(
                    (Transaction.is_fraud.is_(True), 1)
                )
            ).label("fraudulent"),

            func.count(
                case(
                    (Transaction.is_fraud.is_not(None), 1)
                )
            ).label("classified")

        ).where(
            Transaction.currency == currency.upper()
        )

        result = db.execute(query).one()

        fraud_rate = (
            Decimal(result.fraudulent)
            / Decimal(result.classified)
            * Decimal("100")
            if result.classified > 0
            else None
        )

        # ML_STATISTICS_INTEGRATION
        from backend.app.services.ml_statistics import get_ml_statistics
        statistics = {
            "currency": currency.upper(),
            "total_transactions": result.total,
            "total_amount": str(result.total_amount),
            "average_amount": str(
                round(result.average_amount, 2)
            ),
            "maximum_amount": str(result.maximum_amount),
            "minimum_amount": str(result.minimum_amount),
            "completed_transactions": result.completed,
            "pending_transactions": result.pending,
            "failed_transactions": result.failed,
            "reversed_transactions": result.reversed,
            "fraudulent_transactions": result.fraudulent,
            "classified_transactions": result.classified,
            "fraud_rate_percentage": (
                str(round(fraud_rate, 2))
                if fraud_rate is not None
                else None
            )
        }
        return {
            **statistics,
            **get_ml_statistics(db, currency),
        }
