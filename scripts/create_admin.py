from getpass import getpass
from uuid import uuid4

from sqlalchemy import text

from backend.app.db.session import SessionLocal
from backend.app.core.security import hash_password


def main():

    with SessionLocal() as db:

        existing = db.execute(
            text("""
                SELECT id, role, is_active
                FROM users
                WHERE username = 'admin'
            """)
        ).mappings().first()

        if existing:

            if (
                existing["role"] != "ADMIN"
                or not existing["is_active"]
            ):
                raise SystemExit(
                    "Existing admin account is invalid"
                )

            print("Administrator already exists")
            return

        print("\nCreate administrator account")
        print("Username: admin")

        password = getpass(
            "Password (minimum 12 characters): "
        )

        confirmation = getpass("Confirm password: ")

        if password != confirmation:
            raise SystemExit("Passwords do not match")

        if not 12 <= len(password) <= 256:
            raise SystemExit("Invalid password length")

        db.execute(
            text("""
                INSERT INTO users (
                    id, username, password_hash, role
                )
                VALUES (
                    :id, 'admin', :password_hash, 'ADMIN'
                )
            """),
            {
                "id": uuid4(),
                "password_hash": hash_password(password)
            }
        )

        db.commit()

        print("Administrator created successfully")


if __name__ == "__main__":
    main()