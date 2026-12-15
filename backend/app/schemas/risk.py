from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class RiskAssessmentRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False
    )

    transaction_id: UUID

    transaction_type: Literal[
        "PAYMENT", "TRANSFER", "CASH_OUT",
        "CASH_IN", "DEBIT"
    ]

    sender_old_balance: float = Field(
        ge=0, le=1_000_000_000
    )

    receiver_old_balance: float = Field(
        ge=0, le=1_000_000_000
    )

    hour_of_day: int = Field(ge=0, le=23)

    is_merchant_receiver: bool


class AlertUpdateRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    status: Literal[
        "OPEN", "INVESTIGATING",
        "RESOLVED", "FALSE_POSITIVE"
    ]

    assigned_to: str | None = Field(
        default=None, max_length=100
    )

    resolution_notes: str | None = Field(
        default=None, max_length=2000
    )


class ReconciliationRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False,
        str_strip_whitespace=True
    )

    transaction_id: UUID

    external_reference: str = Field(
        min_length=1, max_length=100
    )

    settled_amount: Decimal = Field(
        ge=0, max_digits=20, decimal_places=2
    )

    currency: str = Field(
        pattern=r"^[A-Z]{3}$"
    )

    notes: str | None = Field(
        default=None, max_length=2000
    )