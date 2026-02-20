from pydantic import BaseModel

from app.models.player import Position


class PlayerOut(BaseModel):
    id: int
    user_id: int
    name: str
    position: Position
    elo_rating: float

    model_config = {"from_attributes": True}


class PlayerUpdate(BaseModel):
    name: str | None = None
    position: Position | None = None
