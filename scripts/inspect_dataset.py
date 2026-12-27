
import json
from pathlib import Path
from pprint import pprint

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

files = [
    "restaurants.json",
    "dishes.json",
    "intents.json"
]

for filename in files:
    path = DATA_DIR / filename

    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    print("\n" + "=" * 50)
    print("FILE:", filename)
    print("DATA TYPE:", type(data).__name__)
    print("TOTAL RECORDS:", len(data))
    print("SAMPLE RECORD:")

    if isinstance(data, list):
        pprint(data[0])
    else:
        pprint(list(data.items())[:1])
