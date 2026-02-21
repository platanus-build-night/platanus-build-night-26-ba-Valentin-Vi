import enum
from datetime import date, datetime, time

from sqlalchemy import Date, DateTime, Enum, Float, ForeignKey, String, Time, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.match_request import MatchFormat


class SoloStatus(str, enum.Enum):
    OPEN = "OPEN"
    MATCHED = "MATCHED"
    CANCELLED = "CANCELLED"


class SoloLookupRequest(Base):
    __tablename__ = "solo_lookup_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False)
    format: Mapped[MatchFormat] = mapped_column(Enum(MatchFormat), nullable=False)
    preferred_date: Mapped[date] = mapped_column(Date, nullable=False)
    time_start: Mapped[time] = mapped_column(Time, nullable=False)
    time_end: Mapped[time] = mapped_column(Time, nullable=False)
    search_lat: Mapped[float] = mapped_column(Float, nullable=False)
    search_lng: Mapped[float] = mapped_column(Float, nullable=False)
    search_radius_km: Mapped[float] = mapped_column(Float, default=10.0)
    status: Mapped[SoloStatus] = mapped_column(Enum(SoloStatus), default=SoloStatus.OPEN)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    player: Mapped["Player"] = relationship("Player", back_populates="solo_lookup_requests")  # noqa: F821
    proposals: Mapped[list["FillInProposal"]] = relationship("FillInProposal", back_populates="solo_request")  # noqa: F821
