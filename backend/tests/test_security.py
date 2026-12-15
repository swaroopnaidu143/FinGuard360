import secrets
from uuid import uuid4

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.app.main import app
from backend.app.db.session import SessionLocal
from backend.app.core.security import (
    hash_password,
    verify_password
)


client = TestClient(app)
BASE = "/api/v1"


@pytest.fixture
def accounts():

    users = {}

    with SessionLocal() as db:

        for role in ["ADMIN", "ANALYST", "VIEWER"]:

            user_id = uuid4()
            username = "security_test_" + uuid4().hex
            password = secrets.token_urlsafe(24)

            db.execute(
                text("""
                    INSERT INTO users (
                        id, username, password_hash, role
                    )
                    VALUES (
                        :id, :username,
                        :password_hash, :role
                    )
                """),
                {
                    "id": user_id,
                    "username": username,
                    "password_hash": hash_password(password),
                    "role": role
                }
            )

            users[role] = {
                "id": user_id,
                "username": username,
                "password": password
            }

        db.commit()

    try:
        yield users

    finally:

        with SessionLocal() as db:

            for user in users.values():

                for table in ["audit_logs", "auth_sessions"]:

                    db.execute(
                        text(f"""
                            DELETE FROM {table}
                            WHERE user_id = :id
                        """),
                        {"id": user["id"]}
                    )

                db.execute(
                    text("""
                        DELETE FROM users
                        WHERE id = :id
                    """),
                    {"id": user["id"]}
                )

            db.commit()


def login(accounts, role):

    account = accounts[role]

    response = client.post(
        f"{BASE}/auth/login",
        json={
            "username": account["username"],
            "password": account["password"]
        }
    )

    assert response.status_code == 200, response.text

    return response.json()


def headers(tokens):

    return {
        "Authorization":
            "Bearer " + tokens["access_token"]
    }


def test_password_hashing():

    password = secrets.token_urlsafe(24)
    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$argon2id$")
    assert verify_password(password, hashed)
    assert not verify_password("wrong", hashed)


def test_public_health():

    response = client.get(f"{BASE}/health")

    assert response.status_code == 200


def test_unauthenticated_request():

    response = client.get(f"{BASE}/transactions")

    assert response.status_code == 401


def test_invalid_token():

    response = client.get(
        f"{BASE}/transactions",
        headers={"Authorization": "Bearer invalid"}
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "role", ["ADMIN", "ANALYST", "VIEWER"]
)
def test_login_and_identity(accounts, role):

    tokens = login(accounts, role)

    response = client.get(
        f"{BASE}/auth/me",
        headers=headers(tokens)
    )

    assert response.status_code == 200
    assert response.json()["role"] == role


def test_wrong_password(accounts):

    response = client.post(
        f"{BASE}/auth/login",
        json={
            "username": accounts["ADMIN"]["username"],
            "password": "incorrect-password"
        }
    )

    assert response.status_code == 401


def test_viewer_read_access(accounts):

    tokens = login(accounts, "VIEWER")

    response = client.get(
        f"{BASE}/risk/analytics",
        headers=headers(tokens)
    )

    assert response.status_code == 200, response.text


def test_viewer_write_denied(accounts):

    tokens = login(accounts, "VIEWER")

    response = client.post(
        f"{BASE}/transactions",
        headers=headers(tokens),
        json={}
    )

    assert response.status_code == 403


def test_analyst_write_access(accounts):

    tokens = login(accounts, "ANALYST")

    response = client.post(
        f"{BASE}/transactions",
        headers=headers(tokens),
        json={}
    )

    assert response.status_code == 422


def test_analyst_admin_denied(accounts):

    tokens = login(accounts, "ANALYST")

    response = client.get(
        f"{BASE}/auth/users",
        headers=headers(tokens)
    )

    assert response.status_code == 403


def test_admin_user_access(accounts):

    tokens = login(accounts, "ADMIN")

    response = client.get(
        f"{BASE}/auth/users",
        headers=headers(tokens)
    )

    assert response.status_code == 200

    for user in response.json()["users"]:
        assert "password_hash" not in user


def test_refresh_rotation(accounts):

    old = login(accounts, "ADMIN")

    response = client.post(
        f"{BASE}/auth/refresh",
        json={
            "refresh_token": old["refresh_token"]
        }
    )

    assert response.status_code == 200, response.text

    new = response.json()

    assert new["refresh_token"] != old["refresh_token"]

    assert client.get(
        f"{BASE}/auth/me",
        headers=headers(old)
    ).status_code == 401

    assert client.get(
        f"{BASE}/auth/me",
        headers=headers(new)
    ).status_code == 200

    assert client.post(
        f"{BASE}/auth/refresh",
        json={
            "refresh_token": old["refresh_token"]
        }
    ).status_code == 401


def test_logout_revocation(accounts):

    tokens = login(accounts, "VIEWER")

    response = client.post(
        f"{BASE}/auth/logout",
        headers=headers(tokens)
    )

    assert response.status_code == 200

    assert client.get(
        f"{BASE}/auth/me",
        headers=headers(tokens)
    ).status_code == 401

    assert client.post(
        f"{BASE}/auth/refresh",
        json={
            "refresh_token": tokens["refresh_token"]
        }
    ).status_code == 401


def test_audit_logging(accounts):

    tokens = login(accounts, "ADMIN")

    response = client.get(
        f"{BASE}/auth/audit-logs",
        headers=headers(tokens)
    )

    assert response.status_code == 200

    logs = response.json()["audit_logs"]

    assert any(
        row["action"] == "LOGIN"
        and row["user_id"] == str(
            accounts["ADMIN"]["id"]
        )
        for row in logs
    )


def test_viewer_audit_denied(accounts):

    tokens = login(accounts, "VIEWER")

    response = client.get(
        f"{BASE}/auth/audit-logs",
        headers=headers(tokens)
    )

    assert response.status_code == 403