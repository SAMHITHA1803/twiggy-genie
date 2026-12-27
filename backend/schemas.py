
from typing import Literal
from decimal import Decimal

from pydantic import BaseModel, Field


class ProfileInput(BaseModel):
    name: str | None = None

    diet: Literal[
        "veg", "jain", "eggetarian", "nonveg"
    ]

    allergens: list[str] = Field(default_factory=list)

    city: Literal[
        "Bengaluru", "Mumbai", "Delhi",
        "Hyderabad", "Chennai", "Pune"
    ]

    address: str | None = None

    latitude: float | None = Field(
        default=None, ge=-90, le=90
    )

    longitude: float | None = Field(
        default=None, ge=-180, le=180
    )

    budget: Decimal = Field(
        default=500, gt=0, le=99999999
    )


class SignupInput(ProfileInput):
    email: str
    password: str = Field(min_length=8)


class LoginInput(BaseModel):
    email: str
    password: str

class AddCartItemInput(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=99)


class UpdateCartItemInput(BaseModel):
    quantity: int = Field(ge=0, le=99)

class PlaceOrderInput(BaseModel):
    confirmation_id: str = Field(min_length=1)
    extra_confirmation: bool = False

class ChatInput(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=4000
    )