import secrets
from uuid import uuid4

import pytest

from sqlalchemy import text

from backend.app.db.session import SessionLocal
from backend.app.core.security import (
    hash_password,
    create_session
)


@pytest.fixture(autouse=True)
def authenticate_existing_tests(request):

    module = request.module

    if module.__name__.split(".")[-1] not in {
        "test_fraud", "test_risk"
    }:
        yield
        return

    client = getattr(module, "client", None)

    if client is None:
        yield
        return

    user_id = uuid4()
    username = "integration_" + uuid4().hex

    with SessionLocal() as db:

        db.execute(
            text("""
                INSERT INTO users (
                    id, username, password_hash, role
                )
                VALUES (
                    :id, :username,
                    :password_hash, 'ADMIN'
                )
            """),
            {
                "id": user_id,
                "username": username,
                "password_hash": hash_password(
                    secrets.token_urlsafe(32)
                )
            }
        )

        tokens = create_session(db, user_id)
        db.commit()

    previous = client.headers.get("Authorization")

    client.headers["Authorization"] = (
        "Bearer " + tokens["access_token"]
    )

    try:
        yield

    finally:

        if previous is None:
            client.headers.pop("Authorization", None)
        else:
            client.headers["Authorization"] = previous

        with SessionLocal() as db:

            for table in ["audit_logs", "auth_sessions"]:

                db.execute(
                    text(f"""
                        DELETE FROM {table}
                        WHERE user_id = :id
                    """),
                    {"id": user_id}
                )

            db.execute(
                text("""
                    DELETE FROM users
                    WHERE id = :id
                """),
                {"id": user_id}
            )

            db.commit()