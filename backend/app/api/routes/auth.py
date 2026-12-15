from uuid import uuid4
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import (
    APIRouter, HTTPException, Request, Query
)

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from backend.app.db.session import SessionLocal

from backend.app.schemas.auth import (
    LoginRequest,
    UserCreateRequest,
    RefreshRequest
)

from backend.app.core.security import (
    DUMMY_HASH,
    hash_password,
    verify_password,
    hash_token,
    create_session,
    write_audit
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication and Security"]
)


@router.post("/login")
def login(request: LoginRequest):

    with SessionLocal() as db:

        user = db.execute(
            text("""
                SELECT *
                FROM users
                WHERE username = :username
            """),
            {"username": request.username.lower()}
        ).mappings().first()

        stored_hash = (
            user["password_hash"]
            if user else DUMMY_HASH
        )

        valid = verify_password(
            request.password, stored_hash
        )

        if not user or not valid or not user["is_active"]:

            write_audit(
                db, None, "LOGIN_FAILED",
                "/auth/login", 401
            )

            db.commit()

            raise HTTPException(
                status_code=401,
                detail="Invalid credentials"
            )

        tokens = create_session(db, user["id"])

        write_audit(
            db, user["id"], "LOGIN",
            "/auth/login", 200
        )

        db.commit()

        return {
            **tokens,
            "username": user["username"],
            "role": user["role"]
        }


@router.post("/demo")
def demo_login():
    with SessionLocal() as db:
        db.execute(text(
            "SELECT pg_advisory_xact_lock(3602026)"
        ))

        user = db.execute(text("""
            SELECT id, username, role, is_active
            FROM users
            WHERE username = 'recruiter_demo'
        """)).mappings().first()

        if not user:
            user_id = uuid4()

            db.execute(text("""
                INSERT INTO users
                (id, username, password_hash, role)
                VALUES (:id, 'recruiter_demo', :hash, 'VIEWER')
            """), {
                "id": user_id,
                "hash": hash_password(secrets.token_urlsafe(48))
            })
        else:
            if user["role"] != "VIEWER" or not user["is_active"]:
                raise HTTPException(403, "Demo unavailable")
            user_id = user["id"]

        recent = db.execute(text("""
            SELECT COUNT(*) FROM audit_logs
            WHERE action = 'DEMO_LOGIN'
            AND created_at > CURRENT_TIMESTAMP - INTERVAL '1 minute'
        """)).scalar()

        if recent >= 30:
            raise HTTPException(429, "Demo busy. Try again shortly.")

        tokens = create_session(db, user_id)

        db.execute(text("""
            UPDATE auth_sessions
            SET expires_at = :expiry
            WHERE refresh_hash = :hash
        """), {
            "expiry": datetime.now(timezone.utc) + timedelta(minutes=15),
            "hash": hash_token(tokens["refresh_token"])
        })

        write_audit(db, user_id, "DEMO_LOGIN", "/auth/demo", 200)
        db.commit()

        return {
            "access_token": tokens["access_token"],
            "token_type": "bearer",
            "expires_in": 900,
            "username": "recruiter_demo",
            "role": "VIEWER"
        }


@router.post("/refresh")
def refresh(request: RefreshRequest):

    with SessionLocal() as db:

        session = db.execute(
            text("""
                SELECT s.id, s.user_id
                FROM auth_sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.refresh_hash = :token_hash
                  AND s.revoked_at IS NULL
                  AND s.expires_at > CURRENT_TIMESTAMP
                  AND u.is_active = TRUE
                  AND u.username <> 'recruiter_demo'
                FOR UPDATE OF s
            """),
            {
                "token_hash": hash_token(
                    request.refresh_token
                )
            }
        ).mappings().first()

        if not session:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired refresh token"
            )

        db.execute(
            text("""
                UPDATE auth_sessions
                SET revoked_at = CURRENT_TIMESTAMP
                WHERE id = :id
            """),
            {"id": session["id"]}
        )

        tokens = create_session(
            db, session["user_id"]
        )

        write_audit(
            db, session["user_id"],
            "TOKEN_REFRESH", "/auth/refresh", 200
        )

        db.commit()

        return tokens


@router.post("/logout")
def logout(request: Request):

    user = request.state.user

    with SessionLocal() as db:

        db.execute(
            text("""
                UPDATE auth_sessions
                SET revoked_at = CURRENT_TIMESTAMP
                WHERE id = :id
            """),
            {"id": user["session_id"]}
        )

        db.commit()

    return {"message": "Session revoked"}


@router.get("/me")
def me(request: Request):

    user = request.state.user

    return {
        "id": user["id"],
        "username": user["username"],
        "role": user["role"]
    }


@router.post("/users", status_code=201)
def create_user(request: UserCreateRequest):

    with SessionLocal() as db:

        user_id = uuid4()

        try:

            db.execute(
                text("""
                    INSERT INTO users (
                        id, username,
                        password_hash, role
                    )
                    VALUES (
                        :id, :username,
                        :password_hash, :role
                    )
                """),
                {
                    "id": user_id,
                    "username": request.username.lower(),
                    "password_hash": hash_password(
                        request.password
                    ),
                    "role": request.role
                }
            )

            db.commit()

        except IntegrityError:

            db.rollback()

            raise HTTPException(
                status_code=409,
                detail="Username already exists"
            )

        return {
            "id": user_id,
            "username": request.username.lower(),
            "role": request.role
        }


@router.get("/users")
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100)
):

    with SessionLocal() as db:

        rows = db.execute(
            text("""
                SELECT id, username, role,
                       is_active, created_at
                FROM users
                ORDER BY created_at DESC, id DESC
                LIMIT :limit OFFSET :offset
            """),
            {
                "limit": page_size,
                "offset": (page - 1) * page_size
            }
        ).mappings().all()

        return {
            "users": [dict(row) for row in rows]
        }


@router.get("/audit-logs")
def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100)
):

    with SessionLocal() as db:

        rows = db.execute(
            text("""
                SELECT a.id, a.user_id,
                       u.username, a.action,
                       a.resource, a.status_code,
                       a.created_at
                FROM audit_logs a
                LEFT JOIN users u ON u.id = a.user_id
                ORDER BY a.created_at DESC, a.id DESC
                LIMIT :limit OFFSET :offset
            """),
            {
                "limit": page_size,
                "offset": (page - 1) * page_size
            }
        ).mappings().all()

        return {
            "audit_logs": [dict(row) for row in rows]
        }