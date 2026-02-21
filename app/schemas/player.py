from datetime import datetime

from pydantic import BaseModel

from app.models.player import Position


class PlayerOut(BaseModel):
    id: int
    user_id: int
    name: str
    position: Position
    elo_rating: float
    matches_played: int
    no_show_count: int
    is_banned: bool
    ban_until: datetime | None

    model_config = {"from_attributes": True}


class PlayerPublicOut(BaseModel):
    """Public-safe player profile (no user_id or ban details)."""
    id: int
    name: str
    position: Position
    elo_rating: float
    matches_played: int

    model_config = {"from_attributes": True}


class PlayerUpdate(BaseModel):
    name: str | None = None
    position: Position | None = None
