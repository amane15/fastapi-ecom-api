import enum
from .base import Base
from .refresh_token import RefreshToken
from core.utils import current_datetime
from datetime import datetime, timezone
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, DateTime, LargeBinary, Integer
from sqlalchemy import Enum as SQLEnum, text


class UserRole(enum.Enum):
    CUSTOMER = "customer"
    ADMIN = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    password_hash: Mapped[bytes] = mapped_column(LargeBinary, nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SQLEnum(
            UserRole,
            name="user_role",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        default=UserRole.CUSTOMER.value,
        server_default=text("'customer'"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=current_datetime,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=current_datetime,
        onupdate=current_datetime,
        nullable=False,
    )
    version: Mapped[int] = mapped_column(Integer, default=1, server_default=text("1"))

    refresh_token: Mapped[RefreshToken] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
