import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ProposalStatus(str, enum.Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    DECLINED = "DECLINED"
    EXPIRED = "EXPIRED"


class FillInProposal(Base):
    __tablename__ = "fill_in_proposals"

    id: Mapped[int] = mapped_column(primary_key=True)
    solo_request_id: Mapped[int] = mapped_column(ForeignKey("solo_lookup_requests.id"), nullable=False)
    match_request_id: Mapped[int] = mapped_column(ForeignKey("match_requests.id"), nullable=False)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False)
    elo_snapshot_team: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[ProposalStatus] = mapped_column(Enum(ProposalStatus), default=ProposalStatus.PENDING)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    solo_request: Mapped["SoloLookupRequest"] = relationship("SoloLookupRequest", back_populates="proposals")  # noqa: F821
    match_request: Mapped["MatchRequest"] = relationship("MatchRequest", back_populates="fill_in_proposals")  # noqa: F821
    player: Mapped["Player"] = relationship("Player", back_populates="fill_in_proposals")  # noqa: F821
