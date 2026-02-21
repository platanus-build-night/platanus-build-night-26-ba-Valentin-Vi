from datetime import datetime

from pydantic import BaseModel


class EloHistoryOut(BaseModel):
    id: int
    player_id: int
    match_id: int
    elo_before: float
    elo_after: float
    delta: float
    created_at: datetime

    model_config = {"from_attributes": True}
