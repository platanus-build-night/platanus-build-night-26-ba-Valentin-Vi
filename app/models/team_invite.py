import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class InviteStatus(str, enum.Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    DECLINED = "DECLINED"


class TeamInvite(Base):
    __tablename__ = "team_invites"

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    inviter_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False)
    invited_player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False)
    status: Mapped[InviteStatus] = mapped_column(Enum(InviteStatus), default=InviteStatus.PENDING)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    team: Mapped["Team"] = relationship("Team", back_populates="invites")  # noqa: F821
    inviter: Mapped["Player"] = relationship("Player", back_populates="sent_invites", foreign_keys=[inviter_id])  # noqa: F821
    invited_player: Mapped["Player"] = relationship("Player", back_populates="received_invites", foreign_keys=[invited_player_id])  # noqa: F821
