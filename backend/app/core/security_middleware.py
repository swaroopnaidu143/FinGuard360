import logging

from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from backend.app.core.config import settings
from backend.app.db.session import SessionLocal

from backend.app.core.security import (
    authenticate_access_token,
    write_audit
)


logger = logging.getLogger(__name__)

PREFIX = settings.API_PREFIX.rstrip("/")

PUBLIC_ENDPOINTS = {
    ("GET", "/"),
    ("GET", "/docs"),
    ("GET", "/redoc"),
    ("GET", "/openapi.json"),
    ("GET", "/docs/oauth2-redirect"),
    ("GET", f"{PREFIX}/health"),
    ("POST", f"{PREFIX}/auth/login"),
    ("POST", f"{PREFIX}/auth/refresh"),
    ("POST", f"{PREFIX}/auth/demo")
}


def audit_request(user_id, method, path, status):

    with SessionLocal() as db:

        write_audit(
            db, user_id, method, path, status
        )

        db.commit()


async def security_middleware(request, call_next):

    path = request.url.path
    method = request.method.upper()

    if method == "OPTIONS":
        return await call_next(request)

    if (method, path) in PUBLIC_ENDPOINTS:
        return await call_next(request)

    authorization = request.headers.get(
        "Authorization", ""
    )

    scheme, _, token = authorization.partition(" ")

    if scheme.lower() != "bearer" or not token:

        return JSONResponse(
            status_code=401,
            content={"detail": "Authentication required"},
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:

        user = await run_in_threadpool(
            authenticate_access_token, token
        )

    except Exception:

        logger.exception("Authentication unavailable")

        return JSONResponse(
            status_code=503,
            content={"detail": "Authentication unavailable"}
        )

    if user is None:

        return JSONResponse(
            status_code=401,
            content={"detail": "Invalid or expired token"},
            headers={"WWW-Authenticate": "Bearer"}
        )

    request.state.user = user

    role = user["role"]

    admin_only = (
        path.startswith(f"{PREFIX}/auth/users")
        or path.startswith(f"{PREFIX}/auth/audit-logs")
        or path == f"{PREFIX}/health/database"
    )

    self_service = (
        path == f"{PREFIX}/auth/logout"
        and method == "POST"
    )

    if user["username"] == "recruiter_demo":
        allowed_reads = {
            f"{PREFIX}/auth/me",
            f"{PREFIX}/health",
            f"{PREFIX}/transactions",
            f"{PREFIX}/transactions/statistics",
            f"{PREFIX}/fraud/model-info",
            f"{PREFIX}/risk/assessments",
            f"{PREFIX}/risk/alerts",
            f"{PREFIX}/risk/reconciliations",
            f"{PREFIX}/risk/analytics",
        }

        if not (
            (method == "GET" and path in allowed_reads)
            or self_service
        ):
            return JSONResponse(
                status_code=403,
                content={"detail": "Restricted public demo"}
            )

    forbidden = (
        (admin_only and role != "ADMIN")
        or (
            role == "VIEWER"
            and method not in {"GET", "HEAD"}
            and not self_service
        )
    )

    if forbidden:

        try:

            await run_in_threadpool(
                audit_request,
                user["id"], method, path, 403
            )

        except Exception:
            logger.exception("Audit logging failed")

        return JSONResponse(
            status_code=403,
            content={"detail": "Insufficient permissions"}
        )

    response = await call_next(request)

    if method not in {"GET", "HEAD"} or admin_only:

        try:

            await run_in_threadpool(
                audit_request,
                user["id"], method,
                path, response.status_code
            )

        except Exception:
            logger.exception("Audit logging failed")

    return response