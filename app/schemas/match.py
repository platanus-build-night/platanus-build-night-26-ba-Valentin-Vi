from datetime import date, datetime, time

from pydantic import BaseModel

from app.models.match_request import MatchFormat, RequestStatus
from app.models.match import MatchStatus


class MatchRequestCreate(BaseModel):
    format: MatchFormat
    preferred_date: date
    time_start: time
    time_end: time
    search_lat: float
    search_lng: float
    search_radius_km: float = 10.0
    team_id: int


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

    model_config = {"from_attributes": True}
