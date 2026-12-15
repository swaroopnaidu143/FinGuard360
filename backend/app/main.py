from backend.app.api.routes.risk import router as risk_router

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.config import settings
from backend.app.api.routes import health, transactions
from backend.app.api.routes.fraud import router as fraud_router


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Intelligent Financial Transaction, "
        "Fraud Detection and Risk Analytics Platform"
    ),
    docs_url="/docs",
    redoc_url="/redoc"
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Health API routes
app.include_router(
    health.router,
    prefix=settings.API_PREFIX
)


# Financial transaction API routes
app.include_router(
    transactions.router,
    prefix=settings.API_PREFIX
)


# Fraud detection API routes
app.include_router(
    fraud_router,
    prefix=settings.API_PREFIX
)


# Root endpoint
@app.get("/", tags=["General"])
def root():

    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "message": "Welcome to FinGuard 360 API",
        "documentation": "/docs"
    }


app.include_router(risk_router, prefix=settings.API_PREFIX)


# STEP 14 SECURITY REGISTRATION

from backend.app.api.routes.auth import router as auth_router
from backend.app.core.security_middleware import security_middleware
from fastapi.openapi.utils import get_openapi

app.include_router(
    auth_router,
    prefix=settings.API_PREFIX
)

app.middleware("http")(security_middleware)


def custom_openapi():

    if app.openapi_schema:
        return app.openapi_schema

    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes
    )

    components = schema.setdefault("components", {})

    components.setdefault("securitySchemes", {})[
        "BearerAuth"
    ] = {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT"
    }

    schema["security"] = [{"BearerAuth": []}]

    for path in [
        "/",
        settings.API_PREFIX + "/health",
        settings.API_PREFIX + "/auth/login",
        settings.API_PREFIX + "/auth/refresh",
        settings.API_PREFIX + "/auth/demo"
    ]:

        for operation in schema["paths"].get(path, {}).values():

            if isinstance(operation, dict):
                operation["security"] = []

    app.openapi_schema = schema

    return schema


app.openapi = custom_openapi
