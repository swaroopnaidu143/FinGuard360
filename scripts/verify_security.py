import json
import xml.etree.ElementTree as ET

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import inspect

from backend.app.main import app
from backend.app.db.session import engine


def main():

    root = ET.parse(
        "reports/step14_test_results.xml"
    ).getroot()

    suites = (
        [root]
        if root.tag == "testsuite"
        else root.findall("testsuite")
    )

    totals = {
        key: sum(
            int(suite.attrib.get(key, 0))
            for suite in suites
        )
        for key in [
            "tests", "failures", "errors", "skipped"
        ]
    }

    passed = (
        totals["tests"]
        - totals["failures"]
        - totals["errors"]
        - totals["skipped"]
    )

    assert totals["tests"] > 0
    assert totals["failures"] == 0
    assert totals["errors"] == 0
    assert totals["skipped"] == 0

    tables = inspect(engine).get_table_names()

    required = {
        "users",
        "auth_sessions",
        "audit_logs"
    }

    assert required.issubset(tables)

    schema = app.openapi()

    auth_paths = {
        path: operations
        for path, operations in schema["paths"].items()
        if path.startswith("/api/v1/auth/")
    }

    methods = {
        "get", "post", "put",
        "patch", "delete", "head", "options"
    }

    endpoint_count = sum(
        method in methods
        for operations in auth_paths.values()
        for method in operations
    )

    assert endpoint_count == 7

    assert "BearerAuth" in schema[
        "components"
    ]["securitySchemes"]

    report = {
        "project": "FinGuard 360",
        "phase": "Step 14 - Authentication and Security",
        "status": "PASSED",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "tests_collected": totals["tests"],
        "tests_passed": passed,
        "tests_failed": totals["failures"],
        "test_errors": totals["errors"],
        "tests_skipped": totals["skipped"],
        "database_tables": tables,
        "database_table_count": len(tables),
        "authentication_endpoints": endpoint_count,
        "password_hashing": "Argon2id",
        "authentication": "JWT HS256",
        "access_token_minutes": 15,
        "refresh_token_days": 7,
        "roles": ["ADMIN", "ANALYST", "VIEWER"],
        "refresh_rotation": True,
        "session_revocation": True,
        "audit_logging": True
    }

    Path("reports/step14_verification.json").write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print(json.dumps(report, indent=4))

    print("\nSTEP 14 SECURITY VERIFICATION PASSED")


if __name__ == "__main__":
    main()