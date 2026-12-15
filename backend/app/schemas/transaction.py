
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from uuid import UUID

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator
)


class TransactionType(str, Enum):
    PAYMENT = "payment"
    TRANSFER = "transfer"
    WITHDRAWAL = "withdrawal"
    DEPOSIT = "deposit"
    REFUND = "refund"


class PaymentMethod(str, Enum):
    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    UPI = "upi"
    BANK_TRANSFER = "bank_transfer"
    CASH = "cash"
    WALLET = "wallet"


class TransactionStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REVERSED = "reversed"


class TransactionBase(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    account_id: str = Field(
        min_length=1,
        max_length=50
    )

    amount: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=2
    )

    currency: str = Field(
        default="INR",
        pattern=r"^[A-Z]{3}$"
    )

    transaction_type: TransactionType

    merchant_category: str = Field(
        min_length=1,
        max_length=100
    )

    payment_method: PaymentMethod

    status: TransactionStatus = TransactionStatus.PENDING

    transaction_timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value):

        if isinstance(value, str):
            return value.strip().upper()

        return value

    @field_validator("transaction_timestamp")
    @classmethod
    def validate_timestamp(cls, value):

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "Transaction timestamp must include timezone"
            )

        return value.astimezone(timezone.utc)


class TransactionCreate(TransactionBase):
    pass


class TransactionStatusUpdate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    status: TransactionStatus


class TransactionRiskUpdate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    risk_score: Decimal = Field(
        ge=0,
        le=1,
        max_digits=5,
        decimal_places=4
    )


class TransactionFraudUpdate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    is_fraud: bool


class TransactionResponse(TransactionBase):

    model_config = ConfigDict(from_attributes=True)

    id: UUID

    is_fraud: bool | None = None

    risk_score: Decimal | None = None

    created_at: datetime

    updated_at: datetime


class TransactionListResponse(BaseModel):

    total: int = Field(ge=0)

    page: int = Field(ge=1)

    page_size: int = Field(ge=1, le=100)

    transactions: list[TransactionResponse]
