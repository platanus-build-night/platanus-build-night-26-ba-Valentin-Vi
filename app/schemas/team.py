from datetime import datetime

from pydantic import BaseModel

from app.models.team_invite import InviteStatus
from app.models.team_join_request import JoinRequestStatus
from app.schemas.player import PlayerOut


class TeamCreate(BaseModel):
    name: str
    is_open: bool = True


class TeamOut(BaseModel):
    id: int
    name: str
    captain_id: int
    is_open: bool
    created_at: datetime
    players: list[PlayerOut] = []

    model_config = {"from_attributes": True}


class TeamLeaderboardOut(BaseModel):
    id: int
    name: str
    captain_id: int
    is_open: bool
    player_count: int
    avg_elo: float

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


class JoinRequestCreate(BaseModel):
    pass  # team_id comes from URL path, player from auth


class JoinRequestOut(BaseModel):
    id: int
    team_id: int
    player_id: int
    status: JoinRequestStatus
    created_at: datetime

    model_config = {"from_attributes": True}
