from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.match import Match
from app.models.match_request import MatchRequest, RequestStatus
from app.models.team import Team
from app.services.elo import calculate_team_elo
from app.services.geo import haversine


async def run_matchmaking(request: MatchRequest, db: AsyncSession) -> Match | None:
    """
    Find the best opponent for `request` and create a Match if found.

    Scoring: score = |elo_diff| + distance_penalty
    distance_penalty = max(0, center_distance - (r_a + r_b)) * 10
    Lower score is better.
    """
    # Load requesting team's players for ELO
    team_a_result = await db.execute(
        select(Team).where(Team.id == request.team_id).options(selectinload(Team.players))
    )
    team_a = team_a_result.scalar_one()
    elo_a = calculate_team_elo(team_a.players)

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
        # Time window overlap check
        if request.time_end <= candidate.time_start or candidate.time_end <= request.time_start:
            continue

        # Geo: center-to-center distance must be ≤ sum of radii
        dist = haversine(
            request.search_lat, request.search_lng,
            candidate.search_lat, candidate.search_lng,
        )
        combined_radius = request.search_radius_km + candidate.search_radius_km
        if dist > combined_radius:
            continue

        # Load candidate players for ELO
        team_b_result = await db.execute(
            select(Team).where(Team.id == candidate.team_id).options(selectinload(Team.players))
        )
        team_b = team_b_result.scalar_one()
        elo_b = calculate_team_elo(team_b.players)

        elo_diff = abs(elo_a - elo_b)
        distance_penalty = max(0.0, dist - combined_radius) * 10  # always 0 here but kept for clarity
        score = elo_diff + distance_penalty

        if best is None or score < best[0]:
            best = (score, candidate)

    if best is None:
        return None

    _, opponent_request = best

    # Compute shared time window midpoint for scheduled_time
    shared_start = max(request.time_start, opponent_request.time_start)

    match = Match(
        request_a_id=request.id,
        request_b_id=opponent_request.id,
        team_a_id=request.team_id,
        team_b_id=opponent_request.team_id,
        scheduled_date=request.preferred_date,
        scheduled_time=shared_start,
    )
    db.add(match)

    request.status = RequestStatus.MATCHED
    opponent_request.status = RequestStatus.MATCHED

    await db.commit()
    await db.refresh(match)
    return match
