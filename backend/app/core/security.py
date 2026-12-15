import hashlib
import os
import secrets

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import jwt

from argon2 import PasswordHasher
from argon2.exceptions import (
    VerificationError,
    InvalidHashError
)
from dotenv import load_dotenv
from sqlalchemy import text

from backend.app.db.session import SessionLocal


load_dotenv()

SECRET = os.environ.get("JWT_SECRET")

if not SECRET or len(SECRET) < 32:
    raise RuntimeError("JWT_SECRET is missing or too short")

ALGORITHM = "HS256"
ISSUER = "finguard360"
AUDIENCE = "finguard360-api"

ACCESS_MINUTES = 15
REFRESH_DAYS = 7

password_hasher = PasswordHasher()
DUMMY_HASH = password_hasher.hash(secrets.token_urlsafe(32))


def hash_password(password):

    return password_hasher.hash(password)


def verify_password(password, password_hash):

    try:
        return password_hasher.verify(
            password_hash, password
        )
    except (VerificationError, InvalidHashError):
        return False


def hash_token(token):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def create_access_token(user_id, session_id):

    now = datetime.now(timezone.utc)

    return jwt.encode(
        {
            "sub": str(user_id),
            "sid": str(session_id),
            "type": "access",
            "iss": ISSUER,
            "aud": AUDIENCE,
            "iat": now,
            "exp": now + timedelta(
                minutes=ACCESS_MINUTES
            ),
            "jti": str(uuid4())
        },
        SECRET,
        algorithm=ALGORITHM
    )


def create_session(db, user_id):

    session_id = uuid4()
    refresh_token = secrets.token_urlsafe(64)

    expires_at = (
        datetime.now(timezone.utc)
        + timedelta(days=REFRESH_DAYS)
    )

    db.execute(
        text("""
            INSERT INTO auth_sessions (
                id, user_id, refresh_hash, expires_at
            )
            VALUES (
                :id, :user_id, :refresh_hash, :expires_at
            )
        """),
        {
            "id": session_id,
            "user_id": user_id,
            "refresh_hash": hash_token(refresh_token),
            "expires_at": expires_at
        }
    )

    return {
        "access_token": create_access_token(
            user_id, session_id
        ),
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": ACCESS_MINUTES * 60
    }


def authenticate_access_token(token):

    try:

        payload = jwt.decode(
            token,
            SECRET,
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            audience=AUDIENCE,
            options={
                "require": [
                    "sub", "sid", "exp", "iat",
                    "iss", "aud", "type", "jti"
                ]
            }
        )

        if payload["type"] != "access":
            return None

        user_id = UUID(payload["sub"])
        session_id = UUID(payload["sid"])

    except (jwt.InvalidTokenError, ValueError, TypeError):
        return None

    with SessionLocal() as db:

        user = db.execute(
            text("""
                SELECT u.id, u.username, u.role,
                       s.id AS session_id
                FROM users u
                JOIN auth_sessions s
                    ON s.user_id = u.id
                WHERE u.id = :user_id
                  AND s.id = :session_id
                  AND u.is_active = TRUE
                  AND s.revoked_at IS NULL
                  AND s.expires_at > CURRENT_TIMESTAMP
            """),
            {
                "user_id": user_id,
                "session_id": session_id
            }
        ).mappings().first()

        return dict(user) if user else None


def write_audit(
    db, user_id, action, resource, status_code
):

    db.execute(
        text("""
            INSERT INTO audit_logs (
                id, user_id, action,
                resource, status_code
            )
            VALUES (
                :id, :user_id, :action,
                :resource, :status_code
            )
        """),
        {
            "id": uuid4(),
            "user_id": user_id,
            "action": action,
            "resource": resource,
            "status_code": status_code
        }
    )