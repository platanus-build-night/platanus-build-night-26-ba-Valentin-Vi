from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_player, get_db
from app.models.fill_in_proposal import FillInProposal
from app.models.player import Player
from app.models.solo_lookup_request import SoloLookupRequest, SoloStatus
from app.schemas.solo import (
    FillInProposalDetailOut,
    FillInProposalOut,
    SoloLookupRequestCreate,
    SoloLookupRequestOut,
)
from app.services.solo_matchmaking import (
    accept_fill_in,
    decline_fill_in,
    get_proposal_detail,
    run_solo_matchmaking,
)

router = APIRouter(prefix="/solo", tags=["solo"])


@router.post("/requests", response_model=SoloLookupRequestOut, status_code=status.HTTP_201_CREATED)
async def create_solo_request(
    body: SoloLookupRequestCreate,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    """Create a solo lookup request — player looking to fill into a team."""
    if player.is_banned:
        raise HTTPException(status_code=403, detail="Account is banned")

    req = SoloLookupRequest(
        player_id=player.id,
        **body.model_dump(),
    )
    db.add(req)
    await db.commit()
    await db.refresh(req)
    return req


@router.delete("/requests/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_solo_request(
    request_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    """Cancel an open solo lookup request."""
    result = await db.execute(
        select(SoloLookupRequest).where(SoloLookupRequest.id == request_id)
    )
    req = result.scalar_one_or_none()
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if req.player_id != player.id:
        raise HTTPException(status_code=403, detail="Not your request")
    if req.status != SoloStatus.OPEN:
        raise HTTPException(status_code=409, detail=f"Request is {req.status}, cannot cancel")
    req.status = SoloStatus.CANCELLED
    await db.commit()


@router.post("/requests/{request_id}/match", response_model=FillInProposalOut)
async def trigger_solo_matchmaking(
    request_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    """Run matchmaking for a solo request. Returns the best FillInProposal or 404."""
    result = await db.execute(
        select(SoloLookupRequest).where(SoloLookupRequest.id == request_id)
    )
    req = result.scalar_one_or_none()
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if req.player_id != player.id:
        raise HTTPException(status_code=403, detail="Not your request")
    if req.status != SoloStatus.OPEN:
        raise HTTPException(status_code=409, detail=f"Request is {req.status}")

    proposal = await run_solo_matchmaking(req, db)
    if proposal is None:
        raise HTTPException(status_code=404, detail="No suitable team found")
    return proposal


@router.get("/proposals/me", response_model=list[FillInProposalOut])
async def my_proposals(
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    """List all fill-in proposals for the current player."""
    result = await db.execute(
        select(FillInProposal).where(FillInProposal.player_id == player.id)
    )
    return result.scalars().all()


@router.get("/proposals/{proposal_id}", response_model=FillInProposalDetailOut)
async def get_proposal(
    proposal_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    """Full pitch-view detail for a proposal. Marks expired proposals on read."""
    try:
        detail = await get_proposal_detail(proposal_id, player.id, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return detail


@router.post("/proposals/{proposal_id}/accept", response_model=FillInProposalOut)
async def accept_proposal(
    proposal_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    """Accept a fill-in proposal: instantly join the squad."""
    try:
        proposal = await accept_fill_in(proposal_id, player.id, db)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return proposal


@router.post("/proposals/{proposal_id}/decline", response_model=FillInProposalOut)
async def decline_proposal(
    proposal_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    """Decline a fill-in proposal: re-queue the solo request to OPEN."""
    try:
        proposal = await decline_fill_in(proposal_id, player.id, db)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return proposal
