
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    String,
    Numeric,
    Boolean,
    DateTime,
    CheckConstraint,
    Index,
    func
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.base import Base


class Transaction(Base):

    __tablename__ = "transactions"

    # Unique transaction identifier
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Customer account reference
    account_id: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True
    )

    # Financial information
    amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR"
    )

    transaction_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    merchant_category: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    payment_method: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    # Transaction status
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending"
    )

    # Transaction timestamp
    transaction_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )

    # Confirmed fraud classification
    is_fraud: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True
    )

    # Machine learning fraud risk score
    risk_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 4),
        nullable=True
    )

    # Audit timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    # Database constraints and indexes
    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="ck_transaction_positive_amount"
        ),
        CheckConstraint(
            "risk_score >= 0 AND risk_score <= 1",
            name="ck_transaction_risk_score"
        ),
        CheckConstraint(
            "status IN ('pending', 'completed', 'failed', 'reversed')",
            name="ck_transaction_status"
        ),
        CheckConstraint(
            "currency ~ '^[A-Z]{3}$'",
            name="ck_transaction_currency"
        ),
        Index(
            "ix_transactions_account_timestamp",
            "account_id",
            "transaction_timestamp"
        ),
    )
