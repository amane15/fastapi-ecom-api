from .base import Base
from models.user import User
from models.product import Product
from sqlalchemy import (
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    text,
    Integer,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from core.utils import current_datetime


class Cart(Base):
    __tablename__ = "carts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey(User.id), nullable=True)
    items: Mapped[list["CartItem"]] = relationship(
        back_populates="cart", cascade="all, delete-orphan", lazy="selectin"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=current_datetime, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=current_datetime,
        onupdate=current_datetime,
        nullable=False,
    )
    version: Mapped[int] = mapped_column(Integer, default=1, server_default=text("1"))


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (
        UniqueConstraint("cart_id", "product_id", name="unique_cart_product"),
        CheckConstraint("quantity > 0", name="check_quantity_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    cart_id: Mapped[int] = mapped_column(
        ForeignKey(Cart.id, ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[int] = mapped_column(ForeignKey(Product.id), nullable=False)
    quantity: Mapped[int] = mapped_column(
        nullable=False, default=1, server_default=text("1")
    )
    cart: Mapped[Cart] = relationship(back_populates="items")
    product: Mapped[Product] = relationship(    lazy="selectin")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=current_datetime, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=current_datetime,
        onupdate=current_datetime,
        nullable=False,
    )
    version: Mapped[int] = mapped_column(Integer, default=1, server_default=text("1"))
