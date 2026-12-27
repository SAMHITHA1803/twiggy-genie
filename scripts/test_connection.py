
from sqlalchemy import text
from backend.database import engine

try:
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database(), version();")
        )

        database, version = result.fetchone()

        print("Database connection successful!")
        print("Database:", database)
        print("PostgreSQL version:", version)

except Exception as e:
    print("Database connection failed.")
    print(type(e).__name__)
