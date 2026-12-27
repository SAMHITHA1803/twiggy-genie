
from uuid import UUID

from mcp.server.fastmcp import FastMCP
from starlette.concurrency import run_in_threadpool

from backend.database import SessionLocal
from backend.models import Profile

from backend.mcp_server.middleware import (
    current_user_id
)

from backend.services import (
    restaurant_service,
    cart_service,
    order_service
)


mcp = FastMCP(
    "Twiggy Commerce",
    instructions=(
        "Search restaurants, manage carts and place "
        "food orders safely. Respect dietary restrictions, "
        "allergies and budgets. Always preview an order "
        "and obtain explicit user approval before placing it. "
        "Orders above Rs. 2000 require additional approval."
    ),
    host="0.0.0.0",
    stateless_http=True,
    json_response=True,
    streamable_http_path="/mcp"
)


def execute_service(operation, *args, **kwargs):

    user_id = current_user_id.get()

    if user_id is None:
        raise ValueError("Authentication required")

    with SessionLocal() as db:

        profile = db.get(Profile, user_id)

        if not profile:
            raise ValueError("Profile not found")

        try:
            result = operation(
                db,
                profile,
                *args,
                **kwargs
            )

            return result

        except Exception:
            db.rollback()
            raise


async def run_service(operation, *args, **kwargs):

    return await run_in_threadpool(
        execute_service,
        operation,
        *args,
        **kwargs
    )

@mcp.tool()
async def search_restaurants(
    query: str | None = None,
    cuisine: str | None = None,
    max_price: float | None = None,
    min_rating: float | None = None,
    max_eta: int | None = None,
    veg_only: bool = False,
    limit: int = 10,
    min_spice: int | None = None,
    max_spice: int | None = None,
    exclude_allergens: list[str] | None = None
) -> dict:
    """
    Search open restaurants and matching dishes in the
    authenticated user's city.

    Automatically respects dietary preferences and
    restricted allergens.

    query: Food or restaurant name.
    cuisine: Cuisine such as South Indian or Chinese.
    max_price: Maximum price per dish in INR.
    min_rating: Minimum restaurant rating from 0 to 5.
    max_eta: Maximum delivery time in minutes.
    veg_only: Restrict results to vegetarian dishes.
    limit: Maximum number of restaurants returned.
    min_spice, max_spice: Spice intensity from 0 (mild) to 5 (hot).
    exclude_allergens: Additional allergens to avoid, alongside the profile.
    """

    if not 1 <= limit <= 50:
        raise ValueError("Limit must be between 1 and 50")

    if max_price is not None and not 0 < max_price < float("inf"):
        raise ValueError("Invalid maximum price")

    if min_rating is not None and not 0 <= min_rating <= 5:
        raise ValueError("Invalid rating")

    if max_eta is not None and max_eta <= 0:
        raise ValueError("Invalid maximum ETA")

    results = await run_service(
        restaurant_service.search_restaurants,
        query=query,
        cuisine=cuisine,
        max_price=max_price,
        min_rating=min_rating,
        max_eta=max_eta,
        veg_only=veg_only,
        limit=limit,
        min_spice=min_spice,
        max_spice=max_spice,
        exclude_allergens=exclude_allergens
    )

    return {
        "count": len(results),
        "restaurants": results
    }

@mcp.tool()
async def get_menu(
    restaurant_id: str,
    max_price: float | None = None,
    veg_only: bool = False
) -> dict:
    """
    Retrieve the menu of an open restaurant.

    Returns dish IDs, names, prices, allergens,
    dietary information and estimated delivery times.

    Automatically excludes dishes that violate
    the user's diet or allergen restrictions.
    """

    if max_price is not None and not 0 < max_price < float("inf"):
        raise ValueError("Invalid maximum price")

    return await run_service(
        restaurant_service.get_menu,
        restaurant_id,
        max_price,
        veg_only
    )

@mcp.tool()
async def add_to_cart(
    dish_id: str,
    quantity: int = 1
) -> dict:
    """
    Add a dish to the authenticated user's cart.

    Use a real dish ID returned by search_restaurants
    or get_menu.

    Rejects unsafe dishes and closed restaurants.
    Returns the updated cart, total and budget warnings.
    Adding an item does not place an order.
    """

    return await run_service(
        cart_service.add_to_cart,
        dish_id,
        quantity
    )

@mcp.tool()
async def view_cart() -> dict:
    """
    View the authenticated user's current cart.

    Returns dishes, quantities, prices, total,
    remaining budget, delivery ETA and warnings.
    """

    return await run_service(
        cart_service.view_cart
    )

@mcp.tool()
async def preview_order() -> dict:
    """
    Validate the cart and generate an order preview.

    Returns order details, total, confirmation ID
    and confirmation expiry.

    Does not place an order.

    Show the preview to the user and wait for
    explicit approval before calling place_order.
    """

    return await run_service(
        order_service.preview_order
    )

@mcp.tool()
async def place_order(
    confirmation_id: str,
    extra_confirmation: bool = False
) -> dict:
    """
    Place an order using a valid confirmation ID
    returned by preview_order.

    Only call after explicit user approval.

    For orders above Rs. 2000, obtain an additional
    user confirmation before setting
    extra_confirmation to true.

    Rejects expired, reused, invalid or outdated
    confirmation IDs.
    """

    return await run_service(
        order_service.place_order,
        confirmation_id,
        extra_confirmation
    )

@mcp.tool()
async def track_order(order_id: str) -> dict:
    """
    Retrieve the current status of an order belonging
    to the authenticated user.

    Returns delivery status, ETA and order details.
    """

    return await run_service(
        order_service.track_order,
        UUID(order_id)
    )

@mcp.tool()
async def cancel_order(order_id: str) -> dict:
    """
    Cancel an order belonging to the authenticated user.

    Cancellation is allowed only before food
    preparation begins.
    """

    return await run_service(
        order_service.cancel_order,
        UUID(order_id)
    )

@mcp.tool()
async def update_cart_item(
    dish_id: str,
    quantity: int
) -> dict:
    """
    Set the quantity of an existing cart item.
    Quantity zero removes the item.
    """

    return await run_service(
        cart_service.update_cart_item,
        dish_id,
        quantity
    )


@mcp.tool()
async def remove_from_cart(dish_id: str) -> dict:
    """
    Remove a specific dish from the user's cart.
    """

    return await run_service(
        cart_service.remove_from_cart,
        dish_id
    )


@mcp.tool()
async def clear_cart() -> dict:
    """
    Empty the user's cart.
    Only call when the user requests it.
    """

    return await run_service(
        cart_service.clear_cart
    )


@mcp.tool()
async def list_orders() -> dict:
    """
    Retrieve the authenticated user's recent orders.
    Useful when the user wants to track their latest
    order but does not know its ID.
    """

    orders = await run_service(
        order_service.list_orders
    )

    return {"orders": orders}
