
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from backend.app.db.session import SessionLocal
from backend.app.models.transaction import Transaction
from backend.app.schemas.transaction import (
    TransactionCreate,
    TransactionResponse
)


def test_transaction_model():

    print("=" * 60)
    print("FinGuard360 Transaction Model Testing")
    print("=" * 60)

    sample_data = {
        "account_id": "TEST-ACC-001",
        "amount": "2500.50",
        "currency": "INR",
        "transaction_type": "payment",
        "merchant_category": "electronics",
        "payment_method": "upi",
        "status": "completed",
        "transaction_timestamp": datetime.now(timezone.utc)
    }

    # Test 1: Valid transaction
    validated = TransactionCreate(**sample_data)

    print("[PASS] Valid transaction schema")

    # Test 2: Invalid transaction inputs
    invalid_cases = {
        "Negative amount": {"amount": "-100"},
        "Zero amount": {"amount": "0"},
        "Invalid currency": {"currency": "INVALID"},
        "Invalid payment method": {"payment_method": "unknown"},
        "Invalid status": {"status": "unknown"},
        "Invalid precision": {"amount": "100.123"},
        "Missing timezone": {
            "transaction_timestamp": datetime.now()
        },
        "Unauthorized risk score": {"risk_score": "0.10"}
    }

    for test_name, changes in invalid_cases.items():

        try:
            TransactionCreate(
                **{**sample_data, **changes}
            )

        except ValidationError:
            print(f"[PASS] {test_name} rejected")

        else:
            raise AssertionError(
                f"{test_name} was incorrectly accepted"
            )

    # Test 3: Database operations
    with SessionLocal() as db:

        try:
            transaction = Transaction(
                **validated.model_dump(mode="python")
            )

            db.add(transaction)
            db.flush()
            db.refresh(transaction)

            transaction_id = transaction.id

            print("[PASS] Transaction inserted")
            print(f"Transaction ID: {transaction_id}")

            retrieved = db.execute(
                select(Transaction).where(
                    Transaction.id == transaction_id
                )
            ).scalar_one()

            assert retrieved.amount == Decimal("2500.50")

            print("[PASS] Transaction retrieved")

            response = TransactionResponse.model_validate(
                retrieved
            )

            print("[PASS] Response serialization")
            print(response.model_dump_json(indent=2))

            # Test 4: Database-level constraint
            try:
                with db.begin_nested():

                    invalid_transaction = Transaction(
                        id=uuid4(),
                        **{
                            **validated.model_dump(mode="python"),
                            "amount": Decimal("-500")
                        }
                    )

                    db.add(invalid_transaction)
                    db.flush()

            except IntegrityError as error:
                constraint = getattr(
                    getattr(error.orig, "diag", None),
                    "constraint_name",
                    None
                )

                if constraint != "ck_transaction_positive_amount":
                    raise

                print("[PASS] Database rejected negative amount")

            else:
                raise AssertionError(
                    "Database accepted an invalid amount"
                )

        finally:
            db.rollback()
            print("[PASS] Test data rolled back")

    print("=" * 60)
    print("ALL TRANSACTION MODEL TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    test_transaction_model()
