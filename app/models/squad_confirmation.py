import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class SquadStatus(str, enum.Enum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    DECLINED = "DECLINED"
    WITHDRAWN = "WITHDRAWN"
    NO_SHOW = "NO_SHOW"


class SquadConfirmation(Base):
    __tablename__ = "squad_confirmations"

    id: Mapped[int] = mapped_column(primary_key=True)
    match_request_id: Mapped[int] = mapped_column(ForeignKey("match_requests.id"), nullable=False)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False)
    status: Mapped[SquadStatus] = mapped_column(Enum(SquadStatus), default=SquadStatus.PENDING)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    match_request: Mapped["MatchRequest"] = relationship("MatchRequest", back_populates="squad_confirmations")  # noqa: F821
    player: Mapped["Player"] = relationship("Player", back_populates="squad_confirmations")  # noqa: F821
