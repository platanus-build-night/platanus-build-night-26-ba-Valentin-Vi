import enum
from datetime import date, time

from sqlalchemy import Boolean, Date, Enum, ForeignKey, Integer, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MatchStatus(str, enum.Enum):
    PROPOSED = "PROPOSED"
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
    score_a: Mapped[int | None] = mapped_column(Integer, nullable=True)
    score_b: Mapped[int | None] = mapped_column(Integer, nullable=True)
    elo_applied: Mapped[bool] = mapped_column(Boolean, default=False)

    request_a: Mapped["MatchRequest"] = relationship("MatchRequest", foreign_keys=[request_a_id])  # noqa: F821
    request_b: Mapped["MatchRequest"] = relationship("MatchRequest", foreign_keys=[request_b_id])  # noqa: F821
    team_a: Mapped["Team"] = relationship("Team", foreign_keys=[team_a_id])  # noqa: F821
    team_b: Mapped["Team"] = relationship("Team", foreign_keys=[team_b_id])  # noqa: F821
    field: Mapped["Field"] = relationship("Field", back_populates="matches")  # noqa: F821
    elo_history_entries: Mapped[list["EloHistory"]] = relationship("EloHistory", back_populates="match")  # noqa: F821
    no_show_records: Mapped[list["NoShowRecord"]] = relationship("NoShowRecord", back_populates="match")  # noqa: F821
