from datetime import date, datetime, time

from pydantic import BaseModel

from app.models.match import MatchStatus
from app.models.match_request import MatchFormat, RequestStatus


class MatchRequestCreate(BaseModel):
    format: MatchFormat
    preferred_date: date
    time_start: time
    time_end: time
    search_lat: float
    search_lng: float
    search_radius_km: float = 10.0
    team_id: int
    accepts_fill_ins: bool = False


class MatchRequestPatch(BaseModel):
    accepts_fill_ins: bool | None = None


class MatchRequestOut(BaseModel):
    id: int
    team_id: int
    format: MatchFormat
    preferred_date: date
    time_start: time
    time_end: time
    search_lat: float
    search_lng: float
    search_radius_km: float
    status: RequestStatus
    confirmed_squad_elo: float | None
    required_players: int
    accepts_fill_ins: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class MatchOut(BaseModel):
    id: int
    request_a_id: int
    request_b_id: int
    team_a_id: int
    team_b_id: int
    field_id: int | None
    scheduled_date: date
    scheduled_time: time
    status: MatchStatus
    score_a: int | None
    score_b: int | None
    elo_applied: bool

    model_config = {"from_attributes": True}


class MatchResultInput(BaseModel):
    score_a: int
    score_b: int


class MatchPlayerOut(BaseModel):
    id: int
    name: str
    position: str
    elo_rating: float

    model_config = {"from_attributes": True}


class MatchTeamOut(BaseModel):
    id: int
    name: str
    captain_id: int
    players: list[MatchPlayerOut] = []

    model_config = {"from_attributes": True}


class MatchDetailOut(MatchOut):
    team_a: MatchTeamOut
    team_b: MatchTeamOut
