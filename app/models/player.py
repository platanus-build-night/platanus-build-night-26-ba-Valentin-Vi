import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Position(str, enum.Enum):
    GK = "GK"
    DEF = "DEF"
    MID = "MID"
    FWD = "FWD"


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    position: Mapped[Position] = mapped_column(Enum(Position), nullable=False)
    elo_rating: Mapped[float] = mapped_column(Float, default=1000.0)
    matches_played: Mapped[int] = mapped_column(Integer, default=0)
    no_show_count: Mapped[int] = mapped_column(Integer, default=0)
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False)
    ban_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="player")  # noqa: F821
    teams: Mapped[list["Team"]] = relationship("Team", secondary="team_players", back_populates="players")  # noqa: F821
    captained_teams: Mapped[list["Team"]] = relationship("Team", back_populates="captain", foreign_keys="Team.captain_id")  # noqa: F821
    sent_invites: Mapped[list["TeamInvite"]] = relationship("TeamInvite", back_populates="inviter", foreign_keys="TeamInvite.inviter_id")  # noqa: F821
    received_invites: Mapped[list["TeamInvite"]] = relationship("TeamInvite", back_populates="invited_player", foreign_keys="TeamInvite.invited_player_id")  # noqa: F821
    squad_confirmations: Mapped[list["SquadConfirmation"]] = relationship("SquadConfirmation", back_populates="player")  # noqa: F821
    elo_history_entries: Mapped[list["EloHistory"]] = relationship("EloHistory", back_populates="player")  # noqa: F821
    no_show_records: Mapped[list["NoShowRecord"]] = relationship("NoShowRecord", back_populates="player")  # noqa: F821
    join_requests: Mapped[list["TeamJoinRequest"]] = relationship("TeamJoinRequest", back_populates="player")  # noqa: F821
    solo_lookup_requests: Mapped[list["SoloLookupRequest"]] = relationship("SoloLookupRequest", back_populates="player")  # noqa: F821
    fill_in_proposals: Mapped[list["FillInProposal"]] = relationship("FillInProposal", back_populates="player")  # noqa: F821
