from datetime import datetime

from pydantic import BaseModel

from app.models.squad_confirmation import SquadStatus


class SquadConfirmationOut(BaseModel):
    id: int
    match_request_id: int
    player_id: int
    status: SquadStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class SquadStatusOut(BaseModel):
    request_id: int
    confirmations: list[SquadConfirmationOut]
