from uuid import uuid4

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.app.main import app
from backend.app.db.session import engine


client = TestClient(app)

BASE = "/api/v1/risk"


@pytest.fixture
def transaction_id():

    response = client.post(
        "/api/v1/transactions",
        json={
            "account_id": f"TEST-{uuid4().hex[:12]}",
            "amount": "5000.00",
            "currency": "INR",
            "transaction_type": "payment",
            "merchant_category": "electronics",
            "payment_method": "upi",
            "status": "pending"
        }
    )

    assert response.status_code == 201, response.text

    identifier = response.json()["id"]

    try:

        response = client.patch(
            f"/api/v1/transactions/{identifier}/status",
            json={"status": "completed"}
        )

        assert response.status_code == 200, response.text

        yield identifier

    finally:

        with engine.begin() as conn:

            for table in [
                "fraud_alerts",
                "risk_assessments",
                "reconciliation_records"
            ]:

                conn.execute(
                    text(f"""
                        DELETE FROM {table}
                        WHERE transaction_id = :id
                    """),
                    {"id": identifier}
                )

            conn.execute(
                text("""
                    DELETE FROM transactions
                    WHERE id = :id
                """),
                {"id": identifier}
            )


def assessment_payload(identifier):

    return {
        "transaction_id": identifier,
        "transaction_type": "TRANSFER",
        "sender_old_balance": 5000,
        "receiver_old_balance": 0,
        "hour_of_day": 2,
        "is_merchant_receiver": False
    }


def test_risk_assessment(transaction_id):

    response = client.post(
        f"{BASE}/assess",
        json=assessment_payload(transaction_id)
    )

    assert response.status_code == 201, response.text

    result = response.json()

    assert result["transaction_id"] == transaction_id
    assert "assessment_id" in result
    assert 0 <= result["prediction"]["risk_score"] <= 100


def test_missing_transaction():

    response = client.post(
        f"{BASE}/assess",
        json=assessment_payload(str(uuid4()))
    )

    assert response.status_code == 404


def test_invalid_risk_input(transaction_id):

    payload = assessment_payload(transaction_id)
    payload["sender_old_balance"] = -100

    response = client.post(
        f"{BASE}/assess",
        json=payload
    )

    assert response.status_code == 422


def test_list_assessments():

    response = client.get(f"{BASE}/assessments")

    assert response.status_code == 200
    assert "assessments" in response.json()


def test_list_alerts():

    response = client.get(f"{BASE}/alerts")

    assert response.status_code == 200
    assert "alerts" in response.json()


def test_alert_lifecycle(transaction_id, monkeypatch):

    def mock_prediction(**kwargs):

        return {
            "risk_score": 99.99,
            "model_score": 0.9999,
            "is_fraud": True,
            "risk_level": "HIGH",
            "decision_threshold": 0.99,
            "model_name": "test_model",
            "model_version": "1.0.0"
        }

    monkeypatch.setattr(
        "backend.app.services.risk_service.predict_fraud",
        mock_prediction
    )

    response = client.post(
        f"{BASE}/assess",
        json=assessment_payload(transaction_id)
    )

    assert response.status_code == 201, response.text

    result = response.json()

    assert result["alert_generated"] is True

    alert_id = result["alert_id"]

    response = client.patch(
        f"{BASE}/alerts/{alert_id}",
        json={
            "status": "INVESTIGATING",
            "assigned_to": "Test Analyst"
        }
    )

    assert response.status_code == 200

    response = client.patch(
        f"{BASE}/alerts/{alert_id}",
        json={"status": "RESOLVED"}
    )

    assert response.status_code == 409

    response = client.patch(
        f"{BASE}/alerts/{alert_id}",
        json={
            "status": "RESOLVED",
            "resolution_notes": "Investigation completed"
        }
    )

    assert response.status_code == 200
    assert response.json()["status"] == "RESOLVED"

    response = client.patch(
        f"{BASE}/alerts/{alert_id}",
        json={"status": "OPEN"}
    )

    assert response.status_code == 409


def test_missing_alert():

    response = client.patch(
        f"{BASE}/alerts/{uuid4()}",
        json={"status": "INVESTIGATING"}
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "settled_amount,expected_status",
    [
        ("5000.00", "MATCHED"),
        ("4900.00", "MISMATCHED")
    ]
)
def test_reconciliation(
    transaction_id, settled_amount, expected_status
):

    response = client.post(
        f"{BASE}/reconcile",
        json={
            "transaction_id": transaction_id,
            "external_reference": str(uuid4()),
            "settled_amount": settled_amount,
            "currency": "INR"
        }
    )

    assert response.status_code == 201, response.text
    assert response.json()["status"] == expected_status


def test_duplicate_reconciliation(transaction_id):

    payload = {
        "transaction_id": transaction_id,
        "external_reference": str(uuid4()),
        "settled_amount": "5000.00",
        "currency": "INR"
    }

    first = client.post(
        f"{BASE}/reconcile", json=payload
    )

    second = client.post(
        f"{BASE}/reconcile", json=payload
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_currency_mismatch(transaction_id):

    response = client.post(
        f"{BASE}/reconcile",
        json={
            "transaction_id": transaction_id,
            "external_reference": str(uuid4()),
            "settled_amount": "5000.00",
            "currency": "USD"
        }
    )

    assert response.status_code == 409


def test_list_reconciliations():

    response = client.get(f"{BASE}/reconciliations")

    assert response.status_code == 200
    assert "records" in response.json()


def test_risk_analytics():

    response = client.get(
        f"{BASE}/analytics?currency=INR"
    )

    assert response.status_code == 200

    result = response.json()

    assert "transactions" in result
    assert "risk" in result
    assert "alerts" in result
    assert "reconciliation" in result


def test_invalid_pagination():

    response = client.get(
        f"{BASE}/assessments?page=0"
    )

    assert response.status_code == 422