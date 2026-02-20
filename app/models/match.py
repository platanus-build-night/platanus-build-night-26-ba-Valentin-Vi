import enum
from datetime import date, time

from sqlalchemy import Date, Enum, ForeignKey, Integer, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MatchStatus(str, enum.Enum):
    SCHEDULED = "SCHEDULED"
    PLAYED = "PLAYED"
    CANCELLED = "CANCELLED"


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_a_id: Mapped[int] = mapped_column(ForeignKey("match_requests.id"), nullable=False)
    request_b_id: Mapped[int] = mapped_column(ForeignKey("match_requests.id"), nullable=False)
    team_a_id: Mapped[int] = mapped_column(Integer, ForeignKey("teams.id"), nullable=False)
    team_b_id: Mapped[int] = mapped_column(Integer, ForeignKey("teams.id"), nullable=False)
    field_id: Mapped[int | None] = mapped_column(ForeignKey("fields.id"))
    scheduled_date: Mapped[date] = mapped_column(Date, nullable=False)
    scheduled_time: Mapped[time] = mapped_column(Time, nullable=False)
    status: Mapped[MatchStatus] = mapped_column(Enum(MatchStatus), default=MatchStatus.SCHEDULED)

    request_a: Mapped["MatchRequest"] = relationship("MatchRequest", foreign_keys=[request_a_id])  # noqa: F821
    request_b: Mapped["MatchRequest"] = relationship("MatchRequest", foreign_keys=[request_b_id])  # noqa: F821
    team_a: Mapped["Team"] = relationship("Team", foreign_keys=[team_a_id])  # noqa: F821
    team_b: Mapped["Team"] = relationship("Team", foreign_keys=[team_b_id])  # noqa: F821
    field: Mapped["Field"] = relationship("Field", back_populates="matches")  # noqa: F821
