from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.deps import get_current_player, get_db
from app.models.match import Match, MatchStatus
from app.models.match_request import FORMAT_PLAYER_COUNTS, MatchRequest, RequestStatus
from app.models.player import Player
from app.models.squad_confirmation import SquadConfirmation
from app.models.team import Team
from app.schemas.match import MatchDetailOut, MatchOut, MatchRequestCreate, MatchRequestOut, MatchRequestPatch, MatchResultInput
from app.schemas.squad import SquadConfirmationOut, SquadStatusOut
from app.services.matchmaking import run_matchmaking
from app.services.result import record_match_result
from app.services.squad import confirm_availability, initiate_squad_confirmation, withdraw_from_squad

router = APIRouter(prefix="/matches", tags=["matches"])


# ── Match Requests ─────────────────────────────────────────────────────────────

@router.post("/requests", response_model=MatchRequestOut, status_code=status.HTTP_201_CREATED)
async def create_request(
    body: MatchRequestCreate,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    # Verify player is a member of the team (not just captain)
    team_result = await db.execute(
        select(Team).where(Team.id == body.team_id).options(selectinload(Team.players))
    )
    team = team_result.scalar_one_or_none()
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found")
    if player not in team.players:
        raise HTTPException(status_code=403, detail="You are not a member of this team")

    req = MatchRequest(
        **body.model_dump(),
        required_players=FORMAT_PLAYER_COUNTS[body.format],
        status=RequestStatus.AWAITING_SQUAD,
    )
    db.add(req)
    await db.commit()
    await db.refresh(req)

    await initiate_squad_confirmation(req, db)
    await db.refresh(req)
    return req


@router.get("/requests/me", response_model=list[MatchRequestOut])
async def my_requests(
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    teams_result = await db.execute(
        select(Team.id).join(Team.players).where(Player.id == player.id)
    )
    team_ids = [row[0] for row in teams_result.all()]

    result = await db.execute(
        select(MatchRequest).where(
            MatchRequest.team_id.in_(team_ids),
            MatchRequest.status.in_([RequestStatus.OPEN, RequestStatus.AWAITING_SQUAD]),
        )
    )
    return result.scalars().all()


@router.delete("/requests/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_request(
    request_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    req = await _get_team_member_request(request_id, player, db)
    if req.status not in (RequestStatus.OPEN, RequestStatus.AWAITING_SQUAD):
        raise HTTPException(status_code=409, detail="Request is not cancellable")
    req.status = RequestStatus.CANCELLED
    await db.commit()


@router.post("/requests/{request_id}/match", response_model=MatchOut)
async def trigger_matchmaking(
    request_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    req = await _get_captain_request(request_id, player, db)
    match = await run_matchmaking(req, db)
    if match is None:
        raise HTTPException(status_code=404, detail="No suitable opponent found")
    return match


# ── Squad Endpoints ────────────────────────────────────────────────────────────

@router.get("/requests/{request_id}/squad", response_model=SquadStatusOut)
async def get_squad_status(
    request_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    req_result = await db.execute(select(MatchRequest).where(MatchRequest.id == request_id))
    req = req_result.scalar_one_or_none()
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    confs_result = await db.execute(
        select(SquadConfirmation).where(SquadConfirmation.match_request_id == request_id)
    )
    confs = confs_result.scalars().all()
    return SquadStatusOut(
        request_id=request_id,
        confirmations=[SquadConfirmationOut.model_validate(c) for c in confs],
    )


@router.post("/requests/{request_id}/squad/confirm", response_model=SquadConfirmationOut)
async def confirm_squad(
    request_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    try:
        conf = await confirm_availability(request_id, player.id, db)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return conf


@router.post("/requests/{request_id}/squad/withdraw", response_model=SquadConfirmationOut)
async def withdraw_squad(
    request_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    try:
        conf = await withdraw_from_squad(request_id, player.id, db)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return conf


# ── Match Detail / Accept / Decline ───────────────────────────────────────────

@router.get("/{match_id}", response_model=MatchDetailOut)
async def get_match(match_id: int, db: AsyncSession = Depends(get_db)):
    """Public match detail including both team rosters."""
    result = await db.execute(
        select(Match)
        .where(Match.id == match_id)
        .options(
            selectinload(Match.team_a).selectinload(Team.players),
            selectinload(Match.team_b).selectinload(Team.players),
        )
    )
    match = result.scalar_one_or_none()
    if match is None:
        raise HTTPException(status_code=404, detail="Match not found")
    return match


@router.post("/{match_id}/accept", response_model=MatchOut)
async def accept_match(
    match_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    """Captain of either team accepts a PROPOSED match → SCHEDULED."""
    match = await _get_proposed_match_for_captain(match_id, player, db)
    match.status = MatchStatus.SCHEDULED
    await db.commit()
    await db.refresh(match)
    return match


@router.post("/{match_id}/decline", response_model=MatchOut)
async def decline_match(
    match_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    """Captain of either team declines a PROPOSED match → CANCELLED; requests revert to OPEN."""
    match = await _get_proposed_match_for_captain(match_id, player, db)
    match.status = MatchStatus.CANCELLED

    for req_id in (match.request_a_id, match.request_b_id):
        req_result = await db.execute(select(MatchRequest).where(MatchRequest.id == req_id))
        req = req_result.scalar_one_or_none()
        if req:
            req.status = RequestStatus.OPEN

    await db.commit()
    await db.refresh(match)
    return match


async def _get_proposed_match_for_captain(
    match_id: int, player: Player, db: AsyncSession
) -> Match:
    result = await db.execute(select(Match).where(Match.id == match_id))
    match = result.scalar_one_or_none()
    if match is None:
        raise HTTPException(status_code=404, detail="Match not found")
    if match.status != MatchStatus.PROPOSED:
        raise HTTPException(status_code=409, detail=f"Match is already {match.status}")

    team_a = (await db.execute(select(Team).where(Team.id == match.team_a_id))).scalar_one()
    team_b = (await db.execute(select(Team).where(Team.id == match.team_b_id))).scalar_one()
    if player.id not in (team_a.captain_id, team_b.captain_id):
        raise HTTPException(status_code=403, detail="Only a captain of either team can respond")
    return match


# ── Match Result ───────────────────────────────────────────────────────────────

@router.post("/{match_id}/result", response_model=MatchOut)
async def submit_result(
    match_id: int,
    body: MatchResultInput,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    match_result = await db.execute(select(Match).where(Match.id == match_id))
    match = match_result.scalar_one_or_none()
    if match is None:
        raise HTTPException(status_code=404, detail="Match not found")

    # Only captain of either team can submit the result
    team_a_result = await db.execute(select(Team).where(Team.id == match.team_a_id))
    team_a = team_a_result.scalar_one()
    team_b_result = await db.execute(select(Team).where(Team.id == match.team_b_id))
    team_b = team_b_result.scalar_one()

    if player.id not in (team_a.captain_id, team_b.captain_id):
        raise HTTPException(status_code=403, detail="Only a captain of either team can submit results")

    match = await record_match_result(match, body.score_a, body.score_b, db)
    return match


# ── Fill-In Toggle ─────────────────────────────────────────────────────────────

@router.patch("/requests/{request_id}", response_model=MatchRequestOut)
async def patch_request(
    request_id: int,
    body: MatchRequestPatch,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    """Captain toggles accepts_fill_ins on an AWAITING_SQUAD or OPEN request."""
    req = await _get_captain_any_status_request(request_id, player, db)
    if body.accepts_fill_ins is not None:
        req.accepts_fill_ins = body.accepts_fill_ins
        await db.commit()
        await db.refresh(req)
    return req


# ── My Matches ─────────────────────────────────────────────────────────────────

@router.get("/", response_model=list[MatchOut])
async def my_matches(
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    teams_result = await db.execute(
        select(Team.id).join(Team.players).where(Player.id == player.id)
    )
    team_ids = [row[0] for row in teams_result.all()]

    result = await db.execute(
        select(Match).where(
            or_(Match.team_a_id.in_(team_ids), Match.team_b_id.in_(team_ids))
        )
    )
    return result.scalars().all()


# ── Helpers ────────────────────────────────────────────────────────────────────

async def _get_team_member_request(
    request_id: int, player: Player, db: AsyncSession
) -> MatchRequest:
    """Fetch a request and verify player is a member of its team."""
    result = await db.execute(select(MatchRequest).where(MatchRequest.id == request_id))
    req = result.scalar_one_or_none()
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    team_result = await db.execute(
        select(Team).where(Team.id == req.team_id).options(selectinload(Team.players))
    )
    team = team_result.scalar_one()
    if player not in team.players:
        raise HTTPException(status_code=403, detail="Not your request")
    return req


async def _get_captain_request(
    request_id: int, player: Player, db: AsyncSession
) -> MatchRequest:
    """Fetch a request, verify captain ownership, and require OPEN status."""
    result = await db.execute(select(MatchRequest).where(MatchRequest.id == request_id))
    req = result.scalar_one_or_none()
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    team_result = await db.execute(select(Team).where(Team.id == req.team_id))
    team = team_result.scalar_one()
    if team.captain_id != player.id:
        raise HTTPException(status_code=403, detail="Only the captain can trigger matchmaking")

    if req.status != RequestStatus.OPEN:
        raise HTTPException(status_code=409, detail="Request is not OPEN")
    return req


async def _get_captain_any_status_request(
    request_id: int, player: Player, db: AsyncSession
) -> MatchRequest:
    """Fetch a request and verify captain ownership (any status)."""
    result = await db.execute(select(MatchRequest).where(MatchRequest.id == request_id))
    req = result.scalar_one_or_none()
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    team_result = await db.execute(select(Team).where(Team.id == req.team_id))
    team = team_result.scalar_one()
    if team.captain_id != player.id:
        raise HTTPException(status_code=403, detail="Only the captain can change this setting")
    return req
