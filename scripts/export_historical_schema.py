from pathlib import Path
from sqlalchemy import MetaData, Table, inspect
from sqlalchemy.schema import CreateTable, CreateIndex
from sqlalchemy.dialects import postgresql
from backend.app.db.session import engine

if not inspect(engine).has_table("historical_transactions"):
    raise SystemExit(
        "Original historical_transactions table not found."
    )

metadata = MetaData()

table = Table(
    "historical_transactions",
    metadata,
    autoload_with=engine
)

dialect = postgresql.dialect()

statements = [
    str(
        CreateTable(
            table,
            if_not_exists=True
        ).compile(dialect=dialect)
    ).strip() + ";"
]

for index in sorted(table.indexes, key=lambda i: i.name or ""):
    statements.append(
        str(
            CreateIndex(
                index,
                if_not_exists=True
            ).compile(dialect=dialect)
        ).strip() + ";"
    )

output = Path("reports/historical_schema.sql")

output.write_text(
    "\n\n".join(statements),
    encoding="utf-8"
)

print("Original table structure exported.")
print(f"Columns: {len(table.columns)}")
print(f"Indexes: {len(table.indexes)}")
print(f"Schema file: {output}")
