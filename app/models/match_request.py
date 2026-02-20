import enum
from datetime import date, datetime, time

from sqlalchemy import Date, DateTime, Enum, Float, ForeignKey, String, Time, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MatchFormat(str, enum.Enum):
    V5 = "5v5"
    V7 = "7v7"
    V11 = "11v11"


class RequestStatus(str, enum.Enum):
    OPEN = "OPEN"
    MATCHED = "MATCHED"
    CANCELLED = "CANCELLED"


class MatchRequest(Base):
    __tablename__ = "match_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    format: Mapped[MatchFormat] = mapped_column(Enum(MatchFormat), nullable=False)
    preferred_date: Mapped[date] = mapped_column(Date, nullable=False)
    time_start: Mapped[time] = mapped_column(Time, nullable=False)
    time_end: Mapped[time] = mapped_column(Time, nullable=False)
    search_lat: Mapped[float] = mapped_column(Float, nullable=False)
    search_lng: Mapped[float] = mapped_column(Float, nullable=False)
    search_radius_km: Mapped[float] = mapped_column(Float, default=10.0)
    status: Mapped[RequestStatus] = mapped_column(Enum(RequestStatus), default=RequestStatus.OPEN)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    team: Mapped["Team"] = relationship("Team", back_populates="match_requests")  # noqa: F821
