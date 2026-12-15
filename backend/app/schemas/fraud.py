
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class FraudPredictionRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False
    )

    amount: float = Field(
        ge=0,
        le=1_000_000_000
    )

    transaction_type: Literal[
        "PAYMENT",
        "TRANSFER",
        "CASH_OUT",
        "CASH_IN",
        "DEBIT"
    ]

    sender_old_balance: float = Field(
        ge=0,
        le=1_000_000_000
    )

    receiver_old_balance: float = Field(
        ge=0,
        le=1_000_000_000
    )

    hour_of_day: int = Field(
        ge=0,
        le=23
    )

    is_merchant_receiver: bool


class FraudPredictionResponse(BaseModel):

    risk_score: float = Field(ge=0, le=100)

    model_score: float = Field(ge=0, le=1)

    is_fraud: bool

    risk_level: str

    decision_threshold: float

    model_name: str

    model_version: str

    dataset: str

    synthetic_model: bool
