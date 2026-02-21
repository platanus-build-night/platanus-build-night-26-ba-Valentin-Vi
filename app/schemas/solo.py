from datetime import date, datetime, time

from pydantic import BaseModel

from app.models.fill_in_proposal import ProposalStatus
from app.models.match_request import MatchFormat
from app.models.solo_lookup_request import SoloStatus


class SoloLookupRequestCreate(BaseModel):
    format: MatchFormat
    preferred_date: date
    time_start: time
    time_end: time
    search_lat: float
    search_lng: float
    search_radius_km: float = 10.0


class SoloLookupRequestOut(BaseModel):
    id: int
    player_id: int
    format: MatchFormat
    preferred_date: date
    time_start: time
    time_end: time
    search_lat: float
    search_lng: float
    search_radius_km: float
    status: SoloStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class FillInProposalOut(BaseModel):
    id: int
    solo_request_id: int
    match_request_id: int
    team_id: int
    player_id: int
    elo_snapshot_team: float
    status: ProposalStatus
    expires_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class NearestFieldOut(BaseModel):
    id: int
    name: str
    address: str | None
    latitude: float
    longitude: float
    price_per_match: float | None


class SquadSlotOut(BaseModel):
    player_id: int | None
    name: str | None
    position: str | None
    elo_rating: float | None
    confirmed: bool


class FillInProposalDetailOut(BaseModel):
    id: int
    status: ProposalStatus
    expires_at: datetime
    format: MatchFormat
    preferred_date: date
    time_start: time
    time_end: time
    team_id: int
    team_name: str
    team_elo: float
    team_elo_with_you: float
    open_slots_remaining: int
    your_position: str
    your_elo: float
    squad: list[SquadSlotOut]
    nearest_field: NearestFieldOut | None
