
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from backend.models import (
    Cart,
    CartItem,
    Dish,
    Profile
)

from backend.services.guardrails import (
    check_dish_safety
)

from backend.services.restaurant_service import (
    get_distance,
    calculate_eta
)


def get_or_create_cart(db, user_id):

    statement = (
        insert(Cart)
        .values(user_id=user_id)
        .on_conflict_do_nothing(
            index_elements=["user_id"]
        )
    )

    db.execute(statement)

    return db.scalar(
        select(Cart)
        .where(Cart.user_id == user_id)
        .with_for_update()
    )


def get_cart_items(db, cart_id):

    return db.scalars(
        select(CartItem)
        .where(CartItem.cart_id == cart_id)
    ).all()


def validate_dish(dish, profile):

    if not dish:
        raise ValueError("Dish not found")

    if not dish.restaurant.is_open:
        raise ValueError("Restaurant is closed")

    if dish.restaurant.city != profile.city:
        raise ValueError(
            "Restaurant is outside your city"
        )

    safe, reason = check_dish_safety(
        dish, profile
    )

    if not safe:
        raise ValueError(reason)


def build_cart_response(db, cart, profile):

    items = get_cart_items(db, cart.id)

    total = Decimal("0.00")
    result = []
    warnings = []
    eta_values = []

    for item in items:

        dish = item.dish

        subtotal = dish.price * item.quantity
        total += subtotal

        distance = get_distance(
            profile, dish.restaurant
        )

        eta = calculate_eta(
            distance, dish.prep_minutes
        )

        eta_values.append(eta)

        try:
            validate_dish(dish, profile)

        except ValueError as e:
            warnings.append(
                f"{dish.name}: {str(e)}"
            )

        result.append({
            "dish_id": dish.id,
            "name": dish.name,
            "restaurant_id": dish.restaurant_id,
            "restaurant_name": dish.restaurant.name,
            "quantity": item.quantity,
            "unit_price": float(dish.price),
            "subtotal": float(subtotal),
            "veg_type": dish.veg_type,
            "jain_friendly": dish.jain_friendly,
            "spice_level": dish.spice_level,
            "allergens": dish.allergens,
            "eta_minutes": eta
        })

    if total > profile.budget:
        warnings.append("Cart exceeds your budget")

    return {
        "cart_id": str(cart.id),
        "version": cart.version,
        "items": result,
        "item_count": sum(
            item.quantity for item in items
        ),
        "total": float(total),
        "budget": float(profile.budget),
        "remaining_budget": float(
            profile.budget - total
        ),
        "within_budget": total <= profile.budget,
        "eta_minutes": max(
            eta_values, default=0
        ),
        "warnings": warnings,
        "requires_extra_confirmation": total > 2000
    }


def view_cart(db, profile):

    cart = get_or_create_cart(db, profile.id)

    result = build_cart_response(
        db, cart, profile
    )

    db.commit()

    return result


def add_to_cart(db, profile, dish_id, quantity=1):

    if not 1 <= quantity <= 99:
        raise ValueError("Invalid quantity")

    cart = get_or_create_cart(db, profile.id)

    dish = db.get(Dish, dish_id)

    validate_dish(dish, profile)

    items = get_cart_items(db, cart.id)

    existing_item = next(
        (
            item for item in items
            if item.dish_id == dish_id
        ),
        None
    )

    if existing_item:

        new_quantity = (
            existing_item.quantity + quantity
        )

        if new_quantity > 99:
            raise ValueError(
                "Maximum quantity is 99"
            )

        existing_item.quantity = new_quantity

    else:

        db.add(CartItem(
            cart_id=cart.id,
            dish_id=dish_id,
            quantity=quantity
        ))

    cart.version += 1

    db.flush()

    result = build_cart_response(
        db, cart, profile
    )

    if not result["within_budget"]:
        db.rollback()
        raise ValueError('Cart addition exceeds budget')

    db.commit()

    return result


def update_cart_item(db, profile, dish_id, quantity):

    if not 0 <= quantity <= 99:
        raise ValueError("Invalid quantity")

    cart = get_or_create_cart(db, profile.id)

    item = db.scalar(
        select(CartItem).where(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id
        )
    )

    if not item:
        raise ValueError("Item not found in cart")

    increasing = quantity > item.quantity

    if quantity == 0:

        db.delete(item)

    else:

        if quantity > item.quantity:
            validate_dish(item.dish, profile)

        item.quantity = quantity

    cart.version += 1

    db.flush()

    result = build_cart_response(
        db, cart, profile
    )

    if increasing and not result["within_budget"]:
        db.rollback()
        raise ValueError('Cart addition exceeds budget')

    db.commit()

    return result


def remove_from_cart(db, profile, dish_id):

    return update_cart_item(
        db, profile, dish_id, 0
    )


def clear_cart(db, profile):

    cart = get_or_create_cart(db, profile.id)

    items = get_cart_items(db, cart.id)

    for item in items:
        db.delete(item)

    cart.version += 1

    db.flush()

    result = build_cart_response(
        db, cart, profile
    )

    db.commit()

    return result
