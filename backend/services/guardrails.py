
from backend.models import Dish, Profile


DIET_RULES = {
    "veg": {"veg"},
    "jain": {"veg"},
    "eggetarian": {"veg", "egg"},
    "nonveg": {"veg", "egg", "nonveg"}
}


ALLERGEN_ALIASES = {
    "peanut": "peanuts",
    "groundnut": "peanuts",
    "groundnuts": "peanuts",
    "dairy": "milk",
    "egg": "eggs",
    "soybean": "soy",
    "soybeans": "soy",
    "soya": "soy",
    "tree nut": "tree nuts",
    "sesame seeds": "sesame"
}


def normalize_allergens(allergens):
    normalized = set()

    for allergen in allergens or []:
        value = allergen.strip().lower()
        value = value.replace("_", " ").replace("-", " ")

        if value:
            normalized.add(
                ALLERGEN_ALIASES.get(value, value)
            )

    if "nuts" in normalized:
        normalized.update({"peanuts", "tree nuts"})
    return normalized


def check_diet(dish: Dish, profile: Profile):
    allowed_types = DIET_RULES.get(profile.diet, set())

    if dish.veg_type not in allowed_types:
        return False, "Dish violates dietary preference"

    if profile.diet == "jain" and not dish.jain_friendly:
        return False, "Dish is not Jain-friendly"

    return True, None


def check_allergens(dish: Dish, profile: Profile):
    user_allergens = normalize_allergens(profile.allergens)
    dish_allergens = normalize_allergens(dish.allergens)

    conflicts = user_allergens & dish_allergens

    if conflicts:
        return False, (
            "Contains restricted allergens: "
            + ", ".join(sorted(conflicts))
        )

    return True, None


def check_dish_safety(dish: Dish, profile: Profile):
    diet_safe, reason = check_diet(dish, profile)

    if not diet_safe:
        return False, reason

    allergen_safe, reason = check_allergens(dish, profile)

    if not allergen_safe:
        return False, reason

    return True, None
