from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class NoShowRecord(Base):
    __tablename__ = "no_show_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id"), nullable=False)
    penalty_applied: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    player: Mapped["Player"] = relationship("Player", back_populates="no_show_records")  # noqa: F821
    match: Mapped["Match"] = relationship("Match", back_populates="no_show_records")  # noqa: F821
