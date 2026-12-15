import json
import subprocess
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import MetaData, Table, select, inspect
from backend.app.db.session import engine


def serialize(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if isinstance(value, (Decimal, UUID)):
        return str(value)

    raise TypeError(f"Unsupported type: {type(value)}")


inspector = inspect(engine)
tables = set(inspector.get_table_names())

if "users" not in tables:
    raise SystemExit("Expected users table not found.")

metadata = MetaData()

users = Table("users", metadata, autoload_with=engine)

transactions = Table(
    "transactions",
    metadata,
    autoload_with=engine
)

if "username" not in users.c:
    raise SystemExit("Unexpected user schema.")

with engine.connect() as conn:
    admin = conn.execute(
        select(users).where(users.c.username == "admin")
    ).mappings().first()

    if admin is None:
        raise SystemExit("Local admin account not found.")

    demo = conn.execute(
        select(transactions)
        .where(transactions.c.account_id.like("DEMO-%"))
        .limit(500)
    ).mappings().all()

    payload = {
        "admin": dict(admin),
        "transactions": [dict(row) for row in demo]
    }

receiver = """
import json
import sys
from sqlalchemy import MetaData, Table, select
from sqlalchemy.dialects.postgresql import insert
from backend.app.db.session import engine

payload = json.load(sys.stdin)
metadata = MetaData()

users = Table("users", metadata, autoload_with=engine)
transactions = Table(
    "transactions",
    metadata,
    autoload_with=engine
)

from datetime import datetime, date
from decimal import Decimal
from uuid import UUID

def convert(table, record):
    result = {}

    for column in table.columns:
        if column.name not in record:
            continue

        value = record[column.name]

        if value is not None:
            try:
                kind = column.type.python_type

                if kind is datetime:
                    value = datetime.fromisoformat(value)
                elif kind is date:
                    value = date.fromisoformat(value)
                elif kind is UUID:
                    value = UUID(value)
                elif kind is Decimal:
                    value = Decimal(value)
            except NotImplementedError:
                pass

        result[column.name] = value

    return result

with engine.begin() as conn:
    existing = conn.execute(
        select(users).where(users.c.username == "admin")
    ).first()

    if existing is None:
        conn.execute(
            insert(users).values(
                **convert(users, payload["admin"])
            )
        )

    inserted = 0

    for record in payload["transactions"]:
        result = conn.execute(
            insert(transactions)
            .values(**convert(transactions, record))
            .on_conflict_do_nothing()
        )

        inserted += result.rowcount

print("Docker admin account available.")
print(f"New demo transactions inserted: {inserted}")
"""

result = subprocess.run(
    [
        "docker", "compose",
        "--env-file", ".env.docker",
        "exec", "-T", "backend",
        "python", "-c", receiver
    ],
    input=json.dumps(payload, default=serialize),
    text=True,
    capture_output=True
)

if result.returncode:
    raise SystemExit(
        "Docker data initialization failed. "
        "Inspect table constraints and column types."
    )

print(result.stdout)
print(f"Eligible demo records: {len(demo)}")