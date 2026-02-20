from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_player, get_db
from app.models.match import Match
from app.models.match_request import MatchRequest, RequestStatus
from app.models.player import Player
from app.models.team import Team
from app.schemas.match import MatchOut, MatchRequestCreate, MatchRequestOut
from app.services.matchmaking import run_matchmaking

router = APIRouter(prefix="/matches", tags=["matches"])


@router.post("/requests", response_model=MatchRequestOut, status_code=status.HTTP_201_CREATED)
async def create_request(
    body: MatchRequestCreate,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    # Verify player is in the team
    team_result = await db.execute(select(Team).where(Team.id == body.team_id))
    team = team_result.scalar_one_or_none()
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found")
    if team.captain_id != player.id:
        raise HTTPException(status_code=403, detail="Only the captain can post match requests")

    req = MatchRequest(**body.model_dump())
    db.add(req)
    await db.commit()
    await db.refresh(req)
    return req


@router.get("/requests/me", response_model=list[MatchRequestOut])
async def my_requests(player: Player = Depends(get_current_player), db: AsyncSession = Depends(get_db)):
    # Collect all team IDs for this player
    teams_result = await db.execute(
        select(Team.id).join(Team.players).where(Player.id == player.id)
    )
    team_ids = [row[0] for row in teams_result.all()]

    result = await db.execute(
        select(MatchRequest).where(
            MatchRequest.team_id.in_(team_ids),
            MatchRequest.status == RequestStatus.OPEN,
        )
    )
    return result.scalars().all()


@router.delete("/requests/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_request(
    request_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    req = await _get_owned_request(request_id, player, db)
    req.status = RequestStatus.CANCELLED
    await db.commit()


@router.post("/requests/{request_id}/match", response_model=MatchOut)
async def trigger_matchmaking(
    request_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    req = await _get_owned_request(request_id, player, db)
    match = await run_matchmaking(req, db)
    if match is None:
        raise HTTPException(status_code=404, detail="No suitable opponent found")
    return match


@router.get("/", response_model=list[MatchOut])
async def my_matches(player: Player = Depends(get_current_player), db: AsyncSession = Depends(get_db)):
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


async def _get_owned_request(request_id: int, player: Player, db: AsyncSession) -> MatchRequest:
    result = await db.execute(select(MatchRequest).where(MatchRequest.id == request_id))
    req = result.scalar_one_or_none()
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    # Check player is captain of that team
    team_result = await db.execute(select(Team).where(Team.id == req.team_id))
    team = team_result.scalar_one()
    if team.captain_id != player.id:
        raise HTTPException(status_code=403, detail="Not your request")

    if req.status != RequestStatus.OPEN:
        raise HTTPException(status_code=409, detail="Request is not OPEN")
    return req
