
import hashlib
import json
import secrets

from datetime import datetime, timezone, timedelta
from decimal import Decimal

from sqlalchemy import select

from backend.models import (
    Order,
    OrderItem,
    OrderConfirmation,
    Profile
)

from backend.services.cart_service import (
    get_or_create_cart,
    get_cart_items,
    build_cart_response,
    validate_dish
)


def utc_now():
    return datetime.now(timezone.utc)


def lock_profile(db, user_id):

    return db.scalar(
        select(Profile)
        .where(Profile.id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


def validate_checkout(db, cart, profile):

    items = get_cart_items(db, cart.id)

    if not items:
        raise ValueError("Cart is empty")

    total = Decimal("0.00")

    for item in items:

        validate_dish(item.dish, profile)

        total += item.dish.price * item.quantity

    if total > profile.budget:
        raise ValueError(
            f"Order total ₹{total} exceeds "
            f"your budget of ₹{profile.budget}"
        )

    return items, total


def create_snapshot_hash(items, profile):

    snapshot = {
        "items": sorted([
            {
                "dish_id": item.dish_id,
                "quantity": item.quantity,
                "price": str(item.dish.price)
            }
            for item in items
        ], key=lambda item: item["dish_id"]),

        "diet": profile.diet,
        "allergens": sorted(profile.allergens),
        "city": profile.city,
        "address": profile.address,
        "latitude": profile.latitude,
        "longitude": profile.longitude,
        "budget": str(profile.budget)
    }

    encoded = json.dumps(
        snapshot,
        sort_keys=True
    ).encode("utf-8")

    return hashlib.sha256(encoded).hexdigest()


def preview_order(db, profile):

    profile = lock_profile(db, profile.id)

    cart = get_or_create_cart(db, profile.id)

    items, total = validate_checkout(
        db, cart, profile
    )

    confirmation_id = secrets.token_urlsafe(32)

    expires_at = utc_now() + timedelta(minutes=5)

    confirmation = OrderConfirmation(
        id=confirmation_id,
        user_id=profile.id,
        cart_id=cart.id,
        cart_version=cart.version,
        total=total,
        snapshot_hash=create_snapshot_hash(
            items, profile
        ),
        expires_at=expires_at,
        used=False
    )

    db.add(confirmation)

    result = build_cart_response(
        db, cart, profile
    )

    result.update({
        "confirmation_id": confirmation_id,
        "expires_at": expires_at.isoformat(),
        "delivery_address": (
            profile.address or profile.city
        ),
        "requires_confirmation": True,
        "requires_extra_confirmation": total > 2000,
        "message": "Review and confirm your order"
    })

    db.commit()

    return result


def place_order(
    db,
    profile,
    confirmation_id,
    extra_confirmation=False
):

    profile = lock_profile(db, profile.id)

    cart = get_or_create_cart(db, profile.id)

    confirmation = db.scalar(
        select(OrderConfirmation)
        .where(
            OrderConfirmation.id == confirmation_id,
            OrderConfirmation.user_id == profile.id
        )
        .with_for_update()
    )

    if not confirmation:
        raise ValueError("Invalid confirmation ID")

    if confirmation.used:
        raise ValueError(
            "Confirmation has already been used"
        )

    if confirmation.expires_at <= utc_now():
        raise ValueError(
            "Confirmation expired. Preview again."
        )

    if (
        confirmation.cart_id != cart.id
        or confirmation.cart_version != cart.version
    ):
        raise ValueError(
            "Cart changed. Preview the order again."
        )

    items, total = validate_checkout(
        db, cart, profile
    )

    if total != confirmation.total:
        raise ValueError(
            "Order total changed. Preview again."
        )

    current_hash = create_snapshot_hash(
        items, profile
    )

    if current_hash != confirmation.snapshot_hash:
        raise ValueError(
            "Order details changed. Preview again."
        )

    if total > 2000 and not extra_confirmation:
        raise ValueError(
            "Additional confirmation required "
            "for orders above ₹2000"
        )

    cart_details = build_cart_response(
        db, cart, profile
    )

    order = Order(
        user_id=profile.id,
        confirmation_id=confirmation.id,
        total=total,
        status="PLACED",
        delivery_address=(
            profile.address or profile.city
        ),
        eta_minutes=cart_details["eta_minutes"]
    )

    db.add(order)
    db.flush()

    for item in items:

        dish = item.dish

        db.add(OrderItem(
            order_id=order.id,
            dish_id=dish.id,
            dish_name=dish.name,
            restaurant_name=dish.restaurant.name,
            quantity=item.quantity,
            unit_price=dish.price,
            subtotal=dish.price * item.quantity
        ))

        db.delete(item)

    confirmation.used = True

    cart.version += 1

    db.flush()

    result = serialize_order(order)

    db.commit()

    return result


def serialize_order(order):

    return {
        "order_id": str(order.id),
        "status": order.status,
        "total": float(order.total),
        "delivery_address": order.delivery_address,
        "eta_minutes": order.eta_minutes,
        "created_at": order.created_at.isoformat(),
        "items": [
            {
                "dish_id": item.dish_id,
                "name": item.dish_name,
                "restaurant": item.restaurant_name,
                "quantity": item.quantity,
                "unit_price": float(item.unit_price),
                "subtotal": float(item.subtotal)
            }
            for item in order.items
        ]
    }

def calculate_order_status(order):

    if order.status == "CANCELLED":
        return "CANCELLED"

    elapsed = (
        utc_now() - order.created_at
    ).total_seconds()

    if elapsed < 10:
        return "PLACED"

    if elapsed < 25:
        return "ACCEPTED"

    if elapsed < 60:
        return "PREPARING"

    if elapsed < 120:
        return "OUT_FOR_DELIVERY"

    return "DELIVERED"


def get_user_order(db, user_id, order_id):

    order = db.scalar(
        select(Order)
        .where(
            Order.id == order_id,
            Order.user_id == user_id
        )
        .with_for_update()
    )

    if not order:
        raise ValueError("Order not found")

    return order


def track_order(db, profile, order_id):

    order = get_user_order(
        db, profile.id, order_id
    )

    order.status = calculate_order_status(order)

    result = serialize_order(order)

    elapsed = (
        utc_now() - order.created_at
    ).total_seconds()

    result["simulation_seconds_remaining"] = (
        max(0, 120 - int(elapsed))
        if order.status not in {
            "CANCELLED", "DELIVERED"
        }
        else 0
    )

    db.commit()

    return result


def cancel_order(db, profile, order_id):

    order = get_user_order(
        db, profile.id, order_id
    )

    current_status = calculate_order_status(order)

    if current_status == "CANCELLED":
        raise ValueError(
            "Order is already cancelled"
        )

    if current_status not in {
        "PLACED", "ACCEPTED"
    }:
        raise ValueError(
            "Order cannot be cancelled "
            f"because it is {current_status}"
        )

    order.status = "CANCELLED"
    order.cancelled_at = utc_now()

    result = serialize_order(order)

    db.commit()

    return result


def list_orders(db, profile):

    orders = db.scalars(
        select(Order)
        .where(Order.user_id == profile.id)
        .order_by(Order.created_at.desc())
        .limit(50)
    ).all()

    results = []

    for order in orders:

        result = serialize_order(order)

        result["status"] = calculate_order_status(
            order
        )

        results.append(result)

    return results
