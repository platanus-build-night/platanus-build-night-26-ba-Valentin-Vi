import enum

from sqlalchemy import Enum, Float, ForeignKey, String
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

    user: Mapped["User"] = relationship("User", back_populates="player")  # noqa: F821
    teams: Mapped[list["Team"]] = relationship("Team", secondary="team_players", back_populates="players")  # noqa: F821
    captained_teams: Mapped[list["Team"]] = relationship("Team", back_populates="captain", foreign_keys="Team.captain_id")  # noqa: F821
    sent_invites: Mapped[list["TeamInvite"]] = relationship("TeamInvite", back_populates="inviter", foreign_keys="TeamInvite.inviter_id")  # noqa: F821
    received_invites: Mapped[list["TeamInvite"]] = relationship("TeamInvite", back_populates="invited_player", foreign_keys="TeamInvite.invited_player_id")  # noqa: F821
