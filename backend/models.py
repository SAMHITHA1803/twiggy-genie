
from sqlalchemy import (
    Column, String, Integer, Boolean,
    Text, Float, Numeric, ForeignKey,
    CheckConstraint, JSON
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from backend.database import Base
from uuid import uuid4
from sqlalchemy import UniqueConstraint


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    city = Column(String, nullable=False, index=True)
    cuisine = Column(JSON, nullable=False)
    description = Column(Text)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    rating = Column(Numeric(3, 2))
    open_hours = Column(JSON)
    is_open = Column(Boolean, nullable=False)
    price_band = Column(Integer)

    dishes = relationship(
        "Dish",
        back_populates="restaurant"
    )


class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String, primary_key=True)

    restaurant_id = Column(
        String,
        ForeignKey("restaurants.id"),
        nullable=False,
        index=True
    )

    name = Column(String, nullable=False)
    veg_type = Column(String, nullable=False)
    jain_friendly = Column(Boolean, nullable=False)
    spice_level = Column(Integer, nullable=False)

    allergens = Column(
        ARRAY(String),
        nullable=False
    )

    price = Column(Numeric(10, 2), nullable=False)
    prep_minutes = Column(Integer, nullable=False)
    rating = Column(Numeric(3, 2))

    restaurant = relationship(
        "Restaurant",
        back_populates="dishes"
    )

    __table_args__ = (
        CheckConstraint(
            "veg_type IN ('veg', 'egg', 'nonveg')",
            name="valid_veg_type"
        ),
        CheckConstraint(
            "spice_level BETWEEN 0 AND 5",
            name="valid_spice_level"
        ),
        CheckConstraint(
            "price >= 0",
            name="valid_price"
        ),
        CheckConstraint(
            "prep_minutes >= 0",
            name="valid_prep_time"
        ),
    )

class Profile(Base):
    __tablename__ = "profiles"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True
    )

    name = Column(String)

    diet = Column(
        String,
        nullable=False,
        default="nonveg"
    )

    allergens = Column(
        ARRAY(String),
        nullable=False,
        default=list
    )

    city = Column(String, nullable=False)

    address = Column(Text)

    latitude = Column(Float)
    longitude = Column(Float)

    budget = Column(
        Numeric(10, 2),
        nullable=False,
        default=500
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "diet IN ('veg', 'jain', 'eggetarian', 'nonveg')",
            name="valid_profile_diet"
        ),
        CheckConstraint(
            "budget > 0",
            name="valid_profile_budget"
        ),
    )

class Cart(Base):
    __tablename__ = "carts"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )

    version = Column(
        Integer,
        nullable=False,
        default=0
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    items = relationship(
        "CartItem",
        back_populates="cart",
        cascade="all, delete-orphan"
    )


class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )

    cart_id = Column(
        UUID(as_uuid=True),
        ForeignKey("carts.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    dish_id = Column(
        String,
        ForeignKey("dishes.id"),
        nullable=False
    )

    quantity = Column(
        Integer,
        nullable=False,
        default=1
    )

    cart = relationship(
        "Cart",
        back_populates="items"
    )

    dish = relationship("Dish")

    __table_args__ = (
        UniqueConstraint(
            "cart_id",
            "dish_id",
            name="unique_cart_dish"
        ),
        CheckConstraint(
            "quantity BETWEEN 1 AND 99",
            name="valid_cart_quantity"
        ),
    )

class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id = Column(String, primary_key=True)

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    cart_id = Column(
        UUID(as_uuid=True),
        ForeignKey("carts.id", ondelete="CASCADE"),
        nullable=False
    )

    cart_version = Column(Integer, nullable=False)

    total = Column(Numeric(10, 2), nullable=False)

    snapshot_hash = Column(String, nullable=False)

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    used = Column(
        Boolean,
        default=False,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class Order(Base):
    __tablename__ = "orders"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    confirmation_id = Column(
        String,
        ForeignKey("order_confirmations.id"),
        nullable=False,
        unique=True
    )

    total = Column(Numeric(10, 2), nullable=False)

    status = Column(
        String,
        default="PLACED",
        nullable=False
    )

    delivery_address = Column(Text)

    eta_minutes = Column(Integer, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    cancelled_at = Column(DateTime(timezone=True))

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )

    order_id = Column(
        UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    dish_id = Column(String, nullable=False)

    dish_name = Column(String, nullable=False)

    restaurant_name = Column(String, nullable=False)

    quantity = Column(Integer, nullable=False)

    unit_price = Column(
        Numeric(10, 2),
        nullable=False
    )

    subtotal = Column(
        Numeric(10, 2),
        nullable=False
    )

    order = relationship(
        "Order",
        back_populates="items"
    )
