import json
import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from backend.app.db.session import SessionLocal
from backend.app.models.transaction import Transaction
from backend.app.schemas.transaction import TransactionCreate
from backend.app.services.transaction_service import TransactionService

random.seed(42)

TARGET = 500
PREFIX = "DEMO-FG360-"

categories = [
    "electronics",
    "groceries",
    "travel",
    "healthcare",
    "education",
    "entertainment",
    "restaurants",
    "utilities",
    "shopping",
    "insurance",
]

methods = [
    "upi",
    "credit_card",
    "debit_card",
    "bank_transfer",
]

statuses = [
    "completed",
    "pending",
    "failed",
]

weights = [85, 10, 5]

now = datetime.now(timezone.utc)

created = 0
skipped = 0

with SessionLocal() as db:
    existing = set(
        db.execute(
            select(Transaction.account_id).where(
                Transaction.account_id.like(f"{PREFIX}%")
            )
        ).scalars().all()
    )

    for i in range(1, TARGET + 1):
        account_id = f"{PREFIX}{i:04d}"

        amount = Decimal(
            str(round(random.lognormvariate(7.6, 1.15), 2))
        )

        amount = max(
            Decimal("10.00"),
            min(amount, Decimal("250000.00")),
        )

        category = random.choice(categories)
        method = random.choice(methods)
        status = random.choices(statuses, weights=weights, k=1)[0]

        timestamp = now - timedelta(
            days=random.randint(0, 29),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )

        if account_id in existing:
            skipped += 1
            continue

        payload = TransactionCreate(
            account_id=account_id,
            amount=amount,
            currency="INR",
            transaction_type="payment",
            merchant_category=category,
            payment_method=method,
            status=status,
            transaction_timestamp=timestamp,
        )

        TransactionService.create_transaction(db, payload)

        created += 1

        if created % 100 == 0:
            print(f"Created {created} synthetic transactions")

    final_count = len(
        db.execute(
            select(Transaction.id).where(
                Transaction.account_id.like(f"{PREFIX}%")
            )
        ).scalars().all()
    )

report = {
    "status": "PASSED" if final_count == TARGET else "REQUIRES_ATTENTION",
    "synthetic": True,
    "target_records": TARGET,
    "created": created,
    "skipped_existing": skipped,
    "total_demo_records": final_count,
    "account_prefix": PREFIX,
    "currency": "INR",
    "fraud_labels": "Not assigned",
    "timestamp": datetime.now(timezone.utc).isoformat(),
}

Path("reports").mkdir(exist_ok=True)

Path("reports/demo_data_report.json").write_text(
    json.dumps(report, indent=4),
    encoding="utf-8",
)

print(json.dumps(report, indent=4))

if final_count != TARGET:
    raise SystemExit("Unexpected demo record count")