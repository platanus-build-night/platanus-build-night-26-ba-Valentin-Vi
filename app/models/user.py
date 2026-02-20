import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UserType(str, enum.Enum):
    PLAYER = "PLAYER"
    FIELD_OWNER = "FIELD_OWNER"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    user_type: Mapped[UserType] = mapped_column(Enum(UserType), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    player: Mapped["Player"] = relationship("Player", back_populates="user", uselist=False)  # noqa: F821
    field_owner: Mapped["FieldOwner"] = relationship("FieldOwner", back_populates="user", uselist=False)  # noqa: F821
