
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from sqlalchemy.orm import Session

from backend.database import get_db
from backend.auth import get_current_user
from backend.models import Profile

from backend.services.restaurant_service import (
    search_restaurants,
    get_menu
)


router = APIRouter(
    prefix="/api",
    tags=["Restaurants"]
)


def require_profile(db, user_id):
    profile = db.get(Profile, user_id)

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Profile not found"
        )

    return profile


@router.get("/restaurants/search")
def search(
    query: str | None = None,
    cuisine: str | None = None,
    max_price: float | None = Query(default=None, gt=0),
    min_rating: float | None = Query(
        default=None, ge=0, le=5
    ),
    max_eta: int | None = Query(default=None, gt=0),
    veg_only: bool = False,
    limit: int = Query(default=10, ge=1, le=50),
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = require_profile(db, user_id)

    results = search_restaurants(
        db=db,
        profile=profile,
        query=query,
        cuisine=cuisine,
        max_price=max_price,
        min_rating=min_rating,
        max_eta=max_eta,
        veg_only=veg_only,
        limit=limit
    )

    return {
        "count": len(results),
        "restaurants": results
    }


@router.get("/restaurants/{restaurant_id}/menu")
def menu(
    restaurant_id: str,
    max_price: float | None = Query(default=None, gt=0),
    veg_only: bool = False,
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = require_profile(db, user_id)

    try:
        return get_menu(
            db,
            profile,
            restaurant_id,
            max_price,
            veg_only
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )
