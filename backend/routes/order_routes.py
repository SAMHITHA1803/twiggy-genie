
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from sqlalchemy.orm import Session

from backend.database import get_db
from backend.auth import get_current_user

from backend.schemas import PlaceOrderInput

from backend.routes.restaurant_routes import (
    require_profile
)

from backend.services.order_service import (
    preview_order,
    place_order,
    track_order,
    cancel_order,
    list_orders
)


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"]
)


def execute_order_operation(db, operation, *args):

    try:
        return operation(db, *args)

    except ValueError as e:

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )


@router.post("/preview")
def preview(
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = require_profile(db, user_id)

    return execute_order_operation(
        db, preview_order, profile
    )


@router.post("/place")
def place(
    data: PlaceOrderInput,
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = require_profile(db, user_id)

    return execute_order_operation(
        db,
        place_order,
        profile,
        data.confirmation_id,
        data.extra_confirmation
    )


@router.get("")
def history(
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = require_profile(db, user_id)

    return {
        "orders": list_orders(db, profile)
    }


@router.get("/{order_id}/track")
def track(
    order_id: UUID,
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = require_profile(db, user_id)

    return execute_order_operation(
        db,
        track_order,
        profile,
        order_id
    )


@router.post("/{order_id}/cancel")
def cancel(
    order_id: UUID,
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = require_profile(db, user_id)

    return execute_order_operation(
        db,
        cancel_order,
        profile,
        order_id
    )
