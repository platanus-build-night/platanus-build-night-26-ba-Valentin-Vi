from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Field(Base):
    __tablename__ = "fields"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("field_owners.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    address: Mapped[str | None] = mapped_column(String(255))
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    min_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    min_elo: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_elo: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_per_match: Mapped[float | None] = mapped_column(Float, nullable=True)
    available_formats: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON list e.g. '["5v5","7v7"]'

    owner: Mapped["FieldOwner"] = relationship("FieldOwner", back_populates="fields")  # noqa: F821
    matches: Mapped[list["Match"]] = relationship("Match", back_populates="field")  # noqa: F821
