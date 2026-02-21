from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.field import Field
from app.models.fill_in_proposal import FillInProposal, ProposalStatus
from app.models.match_request import MatchRequest, RequestStatus
from app.models.player import Player
from app.models.solo_lookup_request import SoloLookupRequest, SoloStatus
from app.models.squad_confirmation import SquadConfirmation, SquadStatus
from app.models.team import Team
from app.services.elo import calculate_team_elo
from app.services.geo import bounding_box, haversine
from app.services.squad import _maybe_lock_squad

PROPOSAL_TTL_MINUTES = 5


async def run_solo_matchmaking(
    solo_request: SoloLookupRequest, db: AsyncSession
) -> FillInProposal | None:
    """
    Find the best open fill-in slot for a solo player and create a FillInProposal.
    Scores candidates by ELO proximity. Returns None if no suitable team found.
    """
    # Prevent duplicate pending proposals for the same player
    existing = await db.execute(
        select(FillInProposal).where(
            FillInProposal.player_id == solo_request.player_id,
            FillInProposal.status == ProposalStatus.PENDING,
        )
    )
    if existing.scalar_one_or_none():
        return None

    player_result = await db.execute(
        select(Player).where(Player.id == solo_request.player_id)
    )
    player = player_result.scalar_one()

    # Find AWAITING_SQUAD requests that accept fill-ins and match format + date
    candidates_result = await db.execute(
        select(MatchRequest)
        .where(
            MatchRequest.format == solo_request.format,
            MatchRequest.preferred_date == solo_request.preferred_date,
            MatchRequest.status == RequestStatus.AWAITING_SQUAD,
            MatchRequest.accepts_fill_ins == True,  # noqa: E712
        )
        .options(
            selectinload(MatchRequest.squad_confirmations),
            selectinload(MatchRequest.team).selectinload(Team.players),
        )
    )
    candidates = candidates_result.scalars().all()

    best: tuple[float, MatchRequest, list[Player]] | None = None

    for candidate in candidates:
        # Time window overlap
        if (solo_request.time_end <= candidate.time_start or
                candidate.time_end <= solo_request.time_start):
            continue

        # Geo: overlapping search areas
        dist = haversine(
            solo_request.search_lat, solo_request.search_lng,
            candidate.search_lat, candidate.search_lng,
        )
        if dist > solo_request.search_radius_km + candidate.search_radius_km:
            continue

        # Team must still have open slots
        confirmed_count = sum(
            1 for c in candidate.squad_confirmations
            if c.status == SquadStatus.CONFIRMED
        )
        if confirmed_count >= candidate.required_players:
            continue

        # Player must not already be in this squad or team
        if any(c.player_id == player.id for c in candidate.squad_confirmations):
            continue
        if any(p.id == player.id for p in candidate.team.players):
            continue

        team_elo = calculate_team_elo(candidate.team.players)
        score = abs(player.elo_rating - team_elo)

        if best is None or score < best[0]:
            best = (score, candidate, list(candidate.team.players))

    if best is None:
        return None

    _, match_request, team_players = best
    team_elo = calculate_team_elo(team_players)

    proposal = FillInProposal(
        solo_request_id=solo_request.id,
        match_request_id=match_request.id,
        team_id=match_request.team_id,
        player_id=solo_request.player_id,
        elo_snapshot_team=team_elo,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=PROPOSAL_TTL_MINUTES),
    )
    db.add(proposal)
    solo_request.status = SoloStatus.MATCHED
    await db.commit()
    await db.refresh(proposal)
    return proposal


async def accept_fill_in(
    proposal_id: int, player_id: int, db: AsyncSession
) -> FillInProposal:
    """
    Player accepts the proposal: instantly joins the squad.
    Triggers squad lock check — if now full, request goes OPEN.
    """
    proposal = await _get_pending_proposal(proposal_id, player_id, db)

    db.add(SquadConfirmation(
        match_request_id=proposal.match_request_id,
        player_id=player_id,
        status=SquadStatus.CONFIRMED,
    ))
    proposal.status = ProposalStatus.ACCEPTED

    await db.commit()
    await _maybe_lock_squad(proposal.match_request_id, db)
    await db.refresh(proposal)
    return proposal


async def decline_fill_in(
    proposal_id: int, player_id: int, db: AsyncSession
) -> FillInProposal:
    """Player declines: proposal closed, solo request re-queued to OPEN."""
    proposal = await _get_pending_proposal(proposal_id, player_id, db)
    proposal.status = ProposalStatus.DECLINED

    solo_result = await db.execute(
        select(SoloLookupRequest).where(SoloLookupRequest.id == proposal.solo_request_id)
    )
    solo_req = solo_result.scalar_one()
    solo_req.status = SoloStatus.OPEN

    await db.commit()
    await db.refresh(proposal)
    return proposal


async def get_proposal_detail(
    proposal_id: int, player_id: int, db: AsyncSession
) -> dict:
    """
    Full pitch-view payload for a FillInProposal.
    Checks expiry on read and re-queues solo request if expired.
    """
    proposal_result = await db.execute(
        select(FillInProposal)
        .where(FillInProposal.id == proposal_id)
        .options(selectinload(FillInProposal.match_request))
    )
    proposal = proposal_result.scalar_one_or_none()
    if proposal is None:
        raise ValueError("Proposal not found")
    if proposal.player_id != player_id:
        raise ValueError("Not your proposal")

    await _check_and_expire(proposal, db)

    match_req = proposal.match_request

    # Load confirmed squad with player data
    confs_result = await db.execute(
        select(SquadConfirmation)
        .where(SquadConfirmation.match_request_id == match_req.id)
        .options(selectinload(SquadConfirmation.player))
    )
    confs = confs_result.scalars().all()
    confirmed_players = [c.player for c in confs if c.status == SquadStatus.CONFIRMED]

    # Solo player
    player_result = await db.execute(select(Player).where(Player.id == player_id))
    player = player_result.scalar_one()

    # Team name
    team_result = await db.execute(select(Team).where(Team.id == proposal.team_id))
    team = team_result.scalar_one()

    team_elo = calculate_team_elo(confirmed_players)
    team_elo_with_you = calculate_team_elo(confirmed_players + [player])

    # Build squad slots: confirmed players + open placeholders
    squad = [
        {
            "player_id": p.id,
            "name": p.name,
            "position": p.position,
            "elo_rating": p.elo_rating,
            "confirmed": True,
        }
        for p in confirmed_players
    ]
    open_count = match_req.required_players - len(confirmed_players)
    for _ in range(open_count):
        squad.append({
            "player_id": None,
            "name": None,
            "position": None,
            "elo_rating": None,
            "confirmed": False,
        })

    nearest_field = await _find_nearest_field(
        match_req.search_lat, match_req.search_lng, match_req.search_radius_km, db
    )

    return {
        "id": proposal.id,
        "status": proposal.status,
        "expires_at": proposal.expires_at,
        "format": match_req.format,
        "preferred_date": match_req.preferred_date,
        "time_start": match_req.time_start,
        "time_end": match_req.time_end,
        "team_id": team.id,
        "team_name": team.name,
        "team_elo": team_elo,
        "team_elo_with_you": team_elo_with_you,
        "open_slots_remaining": max(0, open_count - 1),  # -1: this player fills one
        "your_position": player.position,
        "your_elo": player.elo_rating,
        "squad": squad,
        "nearest_field": nearest_field,
    }


# ── Internal helpers ───────────────────────────────────────────────────────────

async def _get_pending_proposal(
    proposal_id: int, player_id: int, db: AsyncSession
) -> FillInProposal:
    result = await db.execute(
        select(FillInProposal).where(FillInProposal.id == proposal_id)
    )
    proposal = result.scalar_one_or_none()
    if proposal is None:
        raise ValueError("Proposal not found")
    if proposal.player_id != player_id:
        raise ValueError("Not your proposal")

    await _check_and_expire(proposal, db)

    if proposal.status != ProposalStatus.PENDING:
        raise ValueError(f"Proposal is not pending (status: {proposal.status})")
    return proposal


async def _check_and_expire(proposal: FillInProposal, db: AsyncSession) -> None:
    """Flip proposal to EXPIRED and re-queue solo request if TTL has passed."""
    if proposal.status != ProposalStatus.PENDING:
        return
    now = datetime.now(timezone.utc)
    expires_aware = proposal.expires_at.replace(tzinfo=timezone.utc)
    if expires_aware > now:
        return

    proposal.status = ProposalStatus.EXPIRED
    solo_result = await db.execute(
        select(SoloLookupRequest).where(SoloLookupRequest.id == proposal.solo_request_id)
    )
    solo_req = solo_result.scalar_one_or_none()
    if solo_req:
        solo_req.status = SoloStatus.OPEN
    await db.commit()


async def _find_nearest_field(
    lat: float, lng: float, radius_km: float, db: AsyncSession
) -> dict | None:
    """Return the nearest active field within the search radius, or None."""
    min_lat, max_lat, min_lng, max_lng = bounding_box(lat, lng, radius_km)
    fields_result = await db.execute(
        select(Field).where(
            Field.is_active == True,  # noqa: E712
            Field.latitude >= min_lat,
            Field.latitude <= max_lat,
            Field.longitude >= min_lng,
            Field.longitude <= max_lng,
        )
    )
    fields = fields_result.scalars().all()

    nearby = [
        (haversine(lat, lng, f.latitude, f.longitude), f)
        for f in fields
        if haversine(lat, lng, f.latitude, f.longitude) <= radius_km
    ]
    if not nearby:
        return None

    _, nearest = min(nearby, key=lambda x: x[0])
    return {
        "id": nearest.id,
        "name": nearest.name,
        "address": nearest.address,
        "latitude": nearest.latitude,
        "longitude": nearest.longitude,
        "price_per_match": nearest.price_per_match,
    }
