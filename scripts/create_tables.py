
from sqlalchemy import text

from backend.database import engine, Base
from backend import models


def create_tables():
    with engine.begin() as connection:
        Base.metadata.create_all(bind=connection)

        for table in [
    "restaurants",
    "dishes",
    "profiles",
    "carts",
    "cart_items",
    "order_confirmations",
    "orders",
    "order_items"
]:
            connection.execute(text(
                f"ALTER TABLE public.{table} "
                "ENABLE ROW LEVEL SECURITY"
            ))

        connection.execute(text("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1
                    FROM pg_constraint
                    WHERE conname = 'profiles_auth_user_fk'
                    AND conrelid = 'public.profiles'::regclass
                ) THEN
                    ALTER TABLE public.profiles
                    ADD CONSTRAINT profiles_auth_user_fk
                    FOREIGN KEY (id)
                    REFERENCES auth.users(id)
                    ON DELETE CASCADE;
                END IF;
            END $$;
        """))

    print("Database tables created successfully!")


if __name__ == "__main__":
    create_tables()
