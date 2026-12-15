from pathlib import Path

p = Path("backend/app/main.py")
source = p.read_text(encoding="utf-8-sig")

backup = Path("backend/app/main.py.step14.bak")

if not backup.exists():
    backup.write_text(source, encoding="utf-8")

marker = "# STEP 14 SECURITY REGISTRATION"

if marker not in source:

    source += """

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
        settings.API_PREFIX + "/auth/refresh"
    ]:

        for operation in schema["paths"].get(path, {}).values():

            if isinstance(operation, dict):
                operation["security"] = []

    app.openapi_schema = schema

    return schema


app.openapi = custom_openapi
"""

    p.write_text(source, encoding="utf-8")

print("Security middleware registered successfully")
print("Authentication router registered successfully")
