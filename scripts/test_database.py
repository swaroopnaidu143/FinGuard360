
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.app.db.session import engine


def test_connection():

    try:
        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT current_database(), current_user")
            )

            database, user = result.one()

            version = connection.execute(
                text("SELECT version()")
            ).scalar()

            print("=" * 60)
            print("FinGuard360 Database Connection Successful!")
            print("=" * 60)
            print(f"Database: {database}")
            print(f"Username: {user}")
            print(f"Server Version: {version}")
            print("SQL Query Execution: SUCCESS")
            print("Connection Status: CONNECTED")
            print("=" * 60)

    except SQLAlchemyError as error:

        print("Database connection failed.")
        print(error)
        raise SystemExit(1)

    finally:
        engine.dispose()


if __name__ == "__main__":
    test_connection()
