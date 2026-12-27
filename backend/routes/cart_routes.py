
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from sqlalchemy.orm import Session

from backend.database import get_db
from backend.auth import get_current_user

from backend.schemas import (
    AddCartItemInput,
    UpdateCartItemInput
)

from backend.routes.restaurant_routes import (
    require_profile
)

from backend.services.cart_service import (
    add_to_cart,
    view_cart,
    update_cart_item,
    remove_from_cart,
    clear_cart
)


router = APIRouter(
    prefix="/api/cart",
    tags=["Cart"]
)


def execute_cart_operation(db, operation, *args):

    try:
        return operation(db, *args)

    except ValueError as e:

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )


@router.get("")
def get_cart(
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = require_profile(db, user_id)

    return view_cart(db, profile)


@router.post("/items")
def add_item(
    data: AddCartItemInput,
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = require_profile(db, user_id)

    return execute_cart_operation(
        db,
        add_to_cart,
        profile,
        data.dish_id,
        data.quantity
    )


@router.put("/items/{dish_id}")
def update_item(
    dish_id: str,
    data: UpdateCartItemInput,
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = require_profile(db, user_id)

    return execute_cart_operation(
        db,
        update_cart_item,
        profile,
        dish_id,
        data.quantity
    )


@router.delete("/items/{dish_id}")
def remove_item(
    dish_id: str,
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = require_profile(db, user_id)

    return execute_cart_operation(
        db,
        remove_from_cart,
        profile,
        dish_id
    )


@router.delete("")
def empty_cart(
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = require_profile(db, user_id)

    return clear_cart(db, profile)
