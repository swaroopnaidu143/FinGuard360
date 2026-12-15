from pathlib import Path
import secrets

path = Path(".env.docker")

if path.exists():
    print("Existing Docker environment preserved.")
    raise SystemExit(0)

db_password = secrets.token_hex(32)
jwt_secret = secrets.token_hex(32)

content = f"""APP_NAME=FinGuard360
APP_VERSION=1.0.0
APP_ENV=development
API_PREFIX=/api/v1
DB_HOST=db
DB_PORT=5432
DB_NAME=finguard360
DB_USER=finguard_user
DB_PASSWORD={db_password}
POSTGRES_DB=finguard360
POSTGRES_USER=finguard_user
POSTGRES_PASSWORD={db_password}
JWT_SECRET_KEY={jwt_secret}
JWT_SECRET={jwt_secret}
JWT_ALGORITHM=HS256
"""

with path.open("x", encoding="utf-8") as file:
    file.write(content)

print("Docker environment generated.")
print("Keep this file private.")