from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Table, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

team_players = Table(
    "team_players",
    Base.metadata,
    Column("team_id", Integer, ForeignKey("teams.id"), primary_key=True),
    Column("player_id", Integer, ForeignKey("players.id"), primary_key=True),
)


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    captain_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False)
    is_open: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    captain: Mapped["Player"] = relationship("Player", back_populates="captained_teams", foreign_keys=[captain_id])  # noqa: F821
    players: Mapped[list["Player"]] = relationship("Player", secondary=team_players, back_populates="teams")  # noqa: F821
    invites: Mapped[list["TeamInvite"]] = relationship("TeamInvite", back_populates="team")  # noqa: F821
    match_requests: Mapped[list["MatchRequest"]] = relationship("MatchRequest", back_populates="team")  # noqa: F821
    join_requests: Mapped[list["TeamJoinRequest"]] = relationship("TeamJoinRequest", back_populates="team")  # noqa: F821
