
import secrets
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Profile
from backend.schemas import (
    ProfileInput,
    SignupInput,
    LoginInput
)
from backend.auth import get_current_user
from backend.supabase_client import (
    get_auth_client,
    get_admin_client
)


router = APIRouter(prefix="/api", tags=["Authentication"])


def profile_values(data: ProfileInput):
    values = data.model_dump(
        exclude={"email", "password"}
    )

    values["allergens"] = sorted({
        allergen.strip().lower()
        for allergen in data.allergens
        if allergen.strip()
    })

    return values


def create_profile(db, user_id, data):
    profile = Profile(
        id=UUID(str(user_id)),
        **profile_values(data)
    )

    db.add(profile)
    db.commit()

    return profile


def serialize_profile(profile):
    return {
        "id": str(profile.id),
        "name": profile.name,
        "diet": profile.diet,
        "allergens": profile.allergens,
        "city": profile.city,
        "address": profile.address,
        "latitude": profile.latitude,
        "longitude": profile.longitude,
        "budget": float(profile.budget)
    }


@router.post("/auth/signup", status_code=201)
def signup(
    data: SignupInput,
    db: Session = Depends(get_db)
):
    admin = get_admin_client()

    try:
        response = admin.auth.admin.create_user({
            "email": data.email,
            "password": data.password,
            "email_confirm": True
        })
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to register user"
        )

    user_id = response.user.id

    try:
        create_profile(db, user_id, data)
    except Exception:
        db.rollback()
        admin.auth.admin.delete_user(str(user_id))
        raise HTTPException(
            status_code=500,
            detail="Unable to create profile"
        )

    return {
        "message": "Account created successfully",
        "user_id": str(user_id)
    }


@router.post("/auth/login")
def login(data: LoginInput):
    try:
        client = get_auth_client()

        response = client.auth.sign_in_with_password({
            "email": data.email,
            "password": data.password
        })

        return {
            "token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "user_id": str(response.user.id)
        }

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )


@router.get("/profile")
def get_profile(
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = db.get(Profile, user_id)

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Profile not found"
        )

    return serialize_profile(profile)


@router.put("/profile")
def update_profile(
    data: ProfileInput,
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = db.get(Profile, user_id)

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Profile not found"
        )

    for key, value in profile_values(data).items():
        setattr(profile, key, value)

    db.commit()

    return serialize_profile(profile)


@router.post("/eval/token")
def create_eval_token(
    data: ProfileInput,
    db: Session = Depends(get_db)
):
    email = f"eval-{uuid4().hex}@example.com"
    password = secrets.token_urlsafe(32)

    admin = get_admin_client()

    response = admin.auth.admin.create_user({
        "email": email,
        "password": password,
        "email_confirm": True
    })

    user_id = response.user.id

    try:
        create_profile(db, user_id, data)

        client = get_auth_client()

        session = client.auth.sign_in_with_password({
            "email": email,
            "password": password
        })

        return {
            "token": session.session.access_token
        }

    except Exception:
        db.rollback()
        admin.auth.admin.delete_user(str(user_id))

        raise HTTPException(
            status_code=500,
            detail="Unable to create evaluation user"
        )
