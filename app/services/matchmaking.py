from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.match import Match, MatchStatus
from app.models.match_request import MatchRequest, RequestStatus
from app.models.team import Team
from app.services.elo import calculate_team_elo
from app.services.geo import haversine


async def _get_team_elo(request: MatchRequest, db: AsyncSession) -> float:
    """Return the confirmed squad ELO snapshot if available, else compute live."""
    if request.confirmed_squad_elo is not None:
        return request.confirmed_squad_elo
    team_result = await db.execute(
        select(Team).where(Team.id == request.team_id).options(selectinload(Team.players))
    )
    team = team_result.scalar_one()
    return calculate_team_elo(team.players)


async def _has_scheduling_conflict(team_id: int, request: MatchRequest, db: AsyncSession) -> bool:
    """Return True if the team already has a SCHEDULED match overlapping this time window."""
    existing_result = await db.execute(
        select(Match).where(
            or_(Match.team_a_id == team_id, Match.team_b_id == team_id),
            Match.scheduled_date == request.preferred_date,
            Match.status.in_([MatchStatus.PROPOSED, MatchStatus.SCHEDULED]),
        )
    )
    for em in existing_result.scalars().all():
        if request.time_start <= em.scheduled_time < request.time_end:
            return True
    return False


async def run_matchmaking(request: MatchRequest, db: AsyncSession) -> Match | None:
    """
    Find the best opponent for `request` and create a Match if found.

    Scoring: score = |elo_diff| + distance_penalty
    distance_penalty = max(0, center_distance - (r_a + r_b)) * 10
    Lower score is better.
    """
    # Check requesting team has no conflict first
    if await _has_scheduling_conflict(request.team_id, request, db):
        return None

    elo_a = await _get_team_elo(request, db)

    # Candidate requests: same format, same date, OPEN, different team
    candidates_result = await db.execute(
        select(MatchRequest)
        .where(
            MatchRequest.format == request.format,
            MatchRequest.preferred_date == request.preferred_date,
            MatchRequest.status == RequestStatus.OPEN,
            MatchRequest.id != request.id,
            MatchRequest.team_id != request.team_id,
        )
        .options(selectinload(MatchRequest.team))
    )
    candidates = candidates_result.scalars().all()

    best: tuple[float, MatchRequest] | None = None

    for candidate in candidates:
        # Time window overlap
        if request.time_end <= candidate.time_start or candidate.time_end <= request.time_start:
            continue

        # Geo: center-to-center ≤ sum of radii
        dist = haversine(
            request.search_lat, request.search_lng,
            candidate.search_lat, candidate.search_lng,
        )
        combined_radius = request.search_radius_km + candidate.search_radius_km
        if dist > combined_radius:
            continue

        # Candidate team must not have a scheduling conflict either
        if await _has_scheduling_conflict(candidate.team_id, candidate, db):
            continue

        elo_b = await _get_team_elo(candidate, db)

        elo_diff = abs(elo_a - elo_b)
        score = elo_diff  # distance already filtered; penalty is always 0 post-filter

        if best is None or score < best[0]:
            best = (score, candidate)

    if best is None:
        return None

    _, opponent_request = best

    shared_start = max(request.time_start, opponent_request.time_start)

    match = Match(
        request_a_id=request.id,
        request_b_id=opponent_request.id,
        team_a_id=request.team_id,
        team_b_id=opponent_request.team_id,
        scheduled_date=request.preferred_date,
        scheduled_time=shared_start,
        status=MatchStatus.PROPOSED,
    )
    db.add(match)

    request.status = RequestStatus.MATCHED
    opponent_request.status = RequestStatus.MATCHED

    await db.commit()
    await db.refresh(match)
    return match
