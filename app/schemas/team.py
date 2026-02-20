from datetime import datetime

from pydantic import BaseModel

from app.models.team_invite import InviteStatus
from app.schemas.player import PlayerOut


class TeamCreate(BaseModel):
    name: str


class TeamOut(BaseModel):
    id: int
    name: str
    captain_id: int
    created_at: datetime
    players: list[PlayerOut] = []

    model_config = {"from_attributes": True}


class InviteCreate(BaseModel):
    player_id: int


class InviteOut(BaseModel):
    id: int
    team_id: int
    inviter_id: int
    invited_player_id: int
    status: InviteStatus
    created_at: datetime

    model_config = {"from_attributes": True}
