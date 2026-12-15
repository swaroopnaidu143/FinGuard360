import os

import pytest
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
FRONTEND = "http://127.0.0.1:5173"


@pytest.fixture(scope="module")
def client():
    with sync_playwright() as playwright:
        context = playwright.request.new_context(
            base_url=BASE,
            timeout=30000,
        )

        yield context

        context.dispose()


@pytest.fixture
def authenticated(client):
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": os.environ["FG_TEST_USERNAME"],
            "password": os.environ["FG_TEST_PASSWORD"],
        },
    )

    assert response.status == 200, "Admin login failed"

    token = response.json().get("access_token")
    assert token, "Access token missing"

    headers = {
        "Authorization": f"Bearer {token}"
    }

    try:
        yield headers
    finally:
        client.post(
            "/api/v1/auth/logout",
            headers=headers,
        )


def test_backend_health(client):
    response = client.get("/api/v1/health")

    assert response.status == 200
    assert response.json()["status"] == "healthy"


def test_frontend_proxy(client):
    response = client.get(
        f"{FRONTEND}/api/v1/health"
    )

    assert response.status == 200
    assert response.json()["status"] == "healthy"


def test_openapi_schema(client):
    response = client.get("/openapi.json")

    assert response.status == 200

    schema = response.json()

    assert "paths" in schema
    assert "/api/v1/auth/login" in schema["paths"]
    assert "/api/v1/transactions" in schema["paths"]


def test_unauthenticated_access(client):
    response = client.get("/api/v1/auth/me")

    assert response.status in (401, 403)


def test_protected_database_access(client):
    response = client.get("/api/v1/health/database")

    assert response.status in (401, 403)


def test_admin_identity(client, authenticated):
    response = client.get(
        "/api/v1/auth/me",
        headers=authenticated,
    )

    assert response.status == 200
    assert response.json()["role"] == "ADMIN"


def test_database_health(client, authenticated):
    response = client.get(
        "/api/v1/health/database",
        headers=authenticated,
    )

    assert response.status == 200


def test_transaction_listing(client, authenticated):
    response = client.get(
        "/api/v1/transactions?page=1&page_size=20",
        headers=authenticated,
    )

    assert response.status == 200

    data = response.json()

    assert data["total"] >= 500
    assert len(data["transactions"]) <= 20


def test_transaction_pagination(client, authenticated):
    first = client.get(
        "/api/v1/transactions?page=1&page_size=10",
        headers=authenticated,
    )

    second = client.get(
        "/api/v1/transactions?page=2&page_size=10",
        headers=authenticated,
    )

    assert first.status == 200
    assert second.status == 200

    first_ids = {
        row["id"]
        for row in first.json()["transactions"]
    }

    second_ids = {
        row["id"]
        for row in second.json()["transactions"]
    }

    assert first_ids
    assert second_ids
    assert not first_ids.intersection(second_ids)


def test_transaction_statistics(client, authenticated):
    response = client.get(
        "/api/v1/transactions/statistics?currency=INR",
        headers=authenticated,
    )

    assert response.status == 200
    assert isinstance(response.json(), dict)


def test_transaction_details(client, authenticated):
    response = client.get(
        "/api/v1/transactions?page=1&page_size=1",
        headers=authenticated,
    )

    assert response.status == 200

    transaction = response.json()["transactions"][0]

    details = client.get(
        f"/api/v1/transactions/{transaction['id']}",
        headers=authenticated,
    )

    assert details.status == 200
    assert details.json()["id"] == transaction["id"]


def test_invalid_pagination(client, authenticated):
    response = client.get(
        "/api/v1/transactions?page=0&page_size=10",
        headers=authenticated,
    )

    assert response.status == 422


def test_missing_transaction(client, authenticated):
    response = client.get(
        "/api/v1/transactions/"
        "00000000-0000-0000-0000-000000000000",
        headers=authenticated,
    )

    assert response.status == 404


def test_logout_token_revocation(client):
    login = client.post(
        "/api/v1/auth/login",
        data={
            "username": os.environ["FG_TEST_USERNAME"],
            "password": os.environ["FG_TEST_PASSWORD"],
        },
    )

    assert login.status == 200

    headers = {
        "Authorization":
            f"Bearer {login.json()['access_token']}"
    }

    before = client.get(
        "/api/v1/auth/me",
        headers=headers,
    )

    assert before.status == 200

    logout = client.post(
        "/api/v1/auth/logout",
        headers=headers,
    )

    assert logout.status == 200

    after = client.get(
        "/api/v1/auth/me",
        headers=headers,
    )

    assert after.status in (401, 403)