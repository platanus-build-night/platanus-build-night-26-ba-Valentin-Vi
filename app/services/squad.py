from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.match_request import MatchRequest, RequestStatus
from app.models.player import Player
from app.models.squad_confirmation import SquadConfirmation, SquadStatus
from app.models.team import Team
from app.services.elo import calculate_team_elo


async def initiate_squad_confirmation(
    request: MatchRequest, db: AsyncSession
) -> list[SquadConfirmation]:
    """
    Create PENDING SquadConfirmation rows for all current team members.
    Sets request status to AWAITING_SQUAD.
    """
    team_result = await db.execute(
        select(Team).where(Team.id == request.team_id).options(selectinload(Team.players))
    )
    team = team_result.scalar_one()

    confirmations = []
    for player in team.players:
        conf = SquadConfirmation(
            match_request_id=request.id,
            player_id=player.id,
            status=SquadStatus.PENDING,
        )
        db.add(conf)
        confirmations.append(conf)

    request.status = RequestStatus.AWAITING_SQUAD
    await db.commit()
    return confirmations


async def confirm_availability(
    request_id: int, player_id: int, db: AsyncSession
) -> SquadConfirmation:
    """Player confirms their availability for a match request."""
    result = await db.execute(
        select(SquadConfirmation).where(
            SquadConfirmation.match_request_id == request_id,
            SquadConfirmation.player_id == player_id,
        )
    )
    conf = result.scalar_one_or_none()
    if conf is None:
        raise ValueError("No squad slot for this player in this request")
    if conf.status not in (SquadStatus.PENDING, SquadStatus.WITHDRAWN):
        raise ValueError(f"Cannot confirm from status {conf.status}")

    conf.status = SquadStatus.CONFIRMED
    await db.commit()
    await db.refresh(conf)

    await _maybe_lock_squad(request_id, db)
    return conf


async def withdraw_from_squad(
    request_id: int, player_id: int, db: AsyncSession
) -> SquadConfirmation:
    """Player withdraws from the squad with notice (before match is scheduled)."""
    result = await db.execute(
        select(SquadConfirmation).where(
            SquadConfirmation.match_request_id == request_id,
            SquadConfirmation.player_id == player_id,
        )
    )
    conf = result.scalar_one_or_none()
    if conf is None:
        raise ValueError("No squad slot for this player in this request")
    if conf.status == SquadStatus.NO_SHOW:
        raise ValueError("Cannot withdraw after no-show has been recorded")

    conf.status = SquadStatus.WITHDRAWN
    await db.commit()
    await db.refresh(conf)
    return conf


async def _maybe_lock_squad(request_id: int, db: AsyncSession) -> None:
    """
    Transition a match request from AWAITING_SQUAD → OPEN when the squad is ready.

    Two lock modes:
    - accepts_fill_ins=False (default): all existing confirmations must be CONFIRMED.
    - accepts_fill_ins=True: no PENDING slots remain AND confirmed count >= required_players.
    """
    req_result = await db.execute(
        select(MatchRequest).where(MatchRequest.id == request_id)
    )
    request = req_result.scalar_one()

    if request.status != RequestStatus.AWAITING_SQUAD:
        return

    confs_result = await db.execute(
        select(SquadConfirmation).where(SquadConfirmation.match_request_id == request_id)
    )
    confs = confs_result.scalars().all()

    if not confs:
        return

    confirmed_count = sum(1 for c in confs if c.status == SquadStatus.CONFIRMED)
    has_pending = any(c.status == SquadStatus.PENDING for c in confs)

    if has_pending:
        return  # Still waiting on team members to respond

    if request.accepts_fill_ins:
        # Need enough confirmed players total (own members + fill-ins)
        if confirmed_count < request.required_players:
            return
    else:
        # Closed squad: every slot must be CONFIRMED
        if not all(c.status == SquadStatus.CONFIRMED for c in confs):
            return

    # Lock: snapshot ELO and open for matchmaking
    player_ids = [c.player_id for c in confs if c.status == SquadStatus.CONFIRMED]
    players_result = await db.execute(
        select(Player).where(Player.id.in_(player_ids))
    )
    players = players_result.scalars().all()

    request.confirmed_squad_elo = calculate_team_elo(players)
    request.status = RequestStatus.OPEN
    await db.commit()
