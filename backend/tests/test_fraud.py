
import pytest

from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.ml.predictor import load_model


client = TestClient(app)

URL = "/api/v1/fraud/predict"

VALID_REQUEST = {
    "amount": 50000,
    "transaction_type": "TRANSFER",
    "sender_old_balance": 50000,
    "receiver_old_balance": 0,
    "hour_of_day": 2,
    "is_merchant_receiver": False
}


def test_model_loading():

    artifact = load_model()

    assert artifact["model"] is not None
    assert len(artifact["features"]) == 12
    assert 0 <= artifact["threshold"] <= 1


def test_model_information():

    response = client.get(
        "/api/v1/fraud/model-info"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_valid_prediction():

    response = client.post(
        URL,
        json=VALID_REQUEST
    )

    assert response.status_code == 200

    result = response.json()

    assert 0 <= result["risk_score"] <= 100
    assert 0 <= result["model_score"] <= 1
    assert isinstance(result["is_fraud"], bool)

    assert result["is_fraud"] == (
        result["model_score"]
        >= result["decision_threshold"]
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("amount", -100),
        ("sender_old_balance", -500),
        ("receiver_old_balance", -100),
        ("hour_of_day", 25),
        ("hour_of_day", -1),
        ("transaction_type", "INVALID")
    ]
)
def test_invalid_inputs(field, value):

    payload = VALID_REQUEST.copy()
    payload[field] = value

    response = client.post(
        URL,
        json=payload
    )

    assert response.status_code == 422


def test_missing_field():

    payload = VALID_REQUEST.copy()

    del payload["amount"]

    response = client.post(
        URL,
        json=payload
    )

    assert response.status_code == 422


def test_zero_balance():

    payload = VALID_REQUEST.copy()

    payload["sender_old_balance"] = 0

    response = client.post(
        URL,
        json=payload
    )

    assert response.status_code == 200


def test_repeatable_prediction():

    first = client.post(
        URL,
        json=VALID_REQUEST
    )

    second = client.post(
        URL,
        json=VALID_REQUEST
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()
