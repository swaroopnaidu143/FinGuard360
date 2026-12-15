
from pathlib import Path
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd


BASE = Path(__file__).resolve().parents[3]

MODEL_PATH = (
    BASE / "artifacts/models/fraud_detector.joblib"
)


@lru_cache(maxsize=1)
def load_model():

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Trained fraud detection model not found"
        )

    return joblib.load(MODEL_PATH)


def predict_fraud(
    amount,
    transaction_type,
    sender_old_balance,
    receiver_old_balance,
    hour_of_day,
    is_merchant_receiver
):

    artifact = load_model()

    amount = float(amount)

    sender_old_balance = float(
        sender_old_balance
    )

    receiver_old_balance = float(
        receiver_old_balance
    )

    features = {
        "amount": amount,

        "log_amount": float(
            np.log1p(amount)
        ),

        "sender_old_balance": sender_old_balance,

        "receiver_old_balance": receiver_old_balance,

        "amount_balance_ratio": (
            amount / sender_old_balance
            if sender_old_balance > 0
            else 0.0
        ),

        "sender_zero_balance": int(
            sender_old_balance == 0
        ),

        "receiver_zero_balance": int(
            receiver_old_balance == 0
        ),

        "exceeds_sender_balance": int(
            amount > sender_old_balance
        ),

        "hour_of_day": hour_of_day,

        "is_night_transaction": int(
            0 <= hour_of_day <= 5
        ),

        "is_merchant_receiver": int(
            is_merchant_receiver
        ),

        "transaction_type": transaction_type
    }

    dataframe = pd.DataFrame(
        [features],
        columns=artifact["features"]
    )

    probability = float(
        artifact["model"].predict_proba(
            dataframe
        )[0, 1]
    )

    threshold = float(
        artifact["threshold"]
    )

    flagged = probability >= threshold

    return {
        "risk_score": round(probability * 100, 4),
        "model_score": probability,
        "is_fraud": bool(flagged),
        "risk_level": (
            "HIGH" if flagged else "LOW"
        ),
        "decision_threshold": threshold,
        "model_name": artifact["model_name"],
        "model_version": artifact["model_version"],
        "dataset": "PaySim",
        "synthetic_model": True
    }
