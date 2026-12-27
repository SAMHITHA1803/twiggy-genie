
import json
from pathlib import Path

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from backend.database import SessionLocal
from backend.models import Restaurant, Dish


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def load_json(filename):
    path = DATA_DIR / filename

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def upsert_records(db, model, records):
    for start in range(0, len(records), 250):
        batch = records[start:start + 250]

        stmt = insert(model).values(batch)

        updates = {
            column.name: stmt.excluded[column.name]
            for column in model.__table__.columns
            if column.name != "id"
        }

        stmt = stmt.on_conflict_do_update(
            index_elements=["id"],
            set_=updates
        )

        db.execute(stmt)


def seed_database():
    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    if not isinstance(restaurants, list):
        raise ValueError("Expected a list of restaurants")

    if not isinstance(dishes, list):
        raise ValueError("Expected a list of dishes")

    if len(restaurants) != 120 or len(dishes) != 3000:
        raise ValueError("Unexpected dataset size")

    print("Dataset loaded successfully!")
    print("Restaurants:", len(restaurants))
    print("Dishes:", len(dishes))

    with SessionLocal() as db:
        with db.begin():
            upsert_records(db, Restaurant, restaurants)
            print("Restaurant records processed")

            upsert_records(db, Dish, dishes)
            print("Dish records processed")

        restaurant_count = db.scalar(
            select(func.count()).select_from(Restaurant)
        )

        dish_count = db.scalar(
            select(func.count()).select_from(Dish)
        )

        print("\nDatabase seeding completed!")
        print("Total restaurants:", restaurant_count)
        print("Total dishes:", dish_count)


if __name__ == "__main__":
    seed_database()
