from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.elo_history import EloHistory
from app.models.match import Match, MatchStatus
from app.models.team import Team
from app.services.elo import calculate_individual_elo_delta, calculate_team_elo


async def record_match_result(
    match: Match,
    score_a: int,
    score_b: int,
    db: AsyncSession,
) -> Match:
    """
    Record the match score and apply ELO deltas to all players.
    Idempotent: if elo_applied is True the match is returned unchanged.
    """
    if match.elo_applied:
        return match

    match.score_a = score_a
    match.score_b = score_b
    match.status = MatchStatus.PLAYED

    if score_a > score_b:
        result_a, result_b = 1.0, 0.0
    elif score_a < score_b:
        result_a, result_b = 0.0, 1.0
    else:
        result_a, result_b = 0.5, 0.5

    team_a_result = await db.execute(
        select(Team).where(Team.id == match.team_a_id).options(selectinload(Team.players))
    )
    team_a = team_a_result.scalar_one()

    team_b_result = await db.execute(
        select(Team).where(Team.id == match.team_b_id).options(selectinload(Team.players))
    )
    team_b = team_b_result.scalar_one()

    elo_team_a = calculate_team_elo(team_a.players)
    elo_team_b = calculate_team_elo(team_b.players)

    for player in team_a.players:
        delta = calculate_individual_elo_delta(
            player_elo=player.elo_rating,
            opponent_team_elo=elo_team_b,
            actual_result=result_a,
            performance_score=result_a,  # MVP: use match result as individual proxy
            matches_played=player.matches_played,
        )
        db.add(EloHistory(
            player_id=player.id,
            match_id=match.id,
            elo_before=player.elo_rating,
            elo_after=player.elo_rating + delta,
            delta=delta,
        ))
        player.elo_rating += delta
        player.matches_played += 1

    for player in team_b.players:
        delta = calculate_individual_elo_delta(
            player_elo=player.elo_rating,
            opponent_team_elo=elo_team_a,
            actual_result=result_b,
            performance_score=result_b,
            matches_played=player.matches_played,
        )
        db.add(EloHistory(
            player_id=player.id,
            match_id=match.id,
            elo_before=player.elo_rating,
            elo_after=player.elo_rating + delta,
            delta=delta,
        ))
        player.elo_rating += delta
        player.matches_played += 1

    match.elo_applied = True
    await db.commit()
    await db.refresh(match)
    return match
