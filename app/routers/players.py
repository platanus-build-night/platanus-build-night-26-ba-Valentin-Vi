from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.deps import get_current_player, get_db
from app.models.elo_history import EloHistory
from app.models.player import Player
from app.models.team import Team
from app.schemas.elo_history import EloHistoryOut
from app.schemas.player import PlayerOut, PlayerPublicOut, PlayerUpdate
from app.schemas.team import TeamOut

router = APIRouter(prefix="/players", tags=["players"])


@router.get("/me", response_model=PlayerOut)
async def get_me(player: Player = Depends(get_current_player)):
    return player


@router.put("/me", response_model=PlayerOut)
async def update_me(
    body: PlayerUpdate,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    if body.name is not None:
        player.name = body.name
    if body.position is not None:
        player.position = body.position
    await db.commit()
    await db.refresh(player)
    return player


@router.get("/me/teams", response_model=list[TeamOut])
async def my_teams(
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    """All teams the current player belongs to."""
    result = await db.execute(
        select(Team)
        .join(Team.players)
        .where(Player.id == player.id)
        .options(selectinload(Team.players))
    )
    return result.scalars().all()


@router.get("/{player_id}", response_model=PlayerPublicOut)
async def get_player(player_id: int, db: AsyncSession = Depends(get_db)):
    """Public player profile — no auth required."""
    result = await db.execute(select(Player).where(Player.id == player_id))
    player = result.scalar_one_or_none()
    if player is None:
        raise HTTPException(status_code=404, detail="Player not found")
    return player


@router.get("/{player_id}/elo", response_model=list[EloHistoryOut])
async def get_elo_history(player_id: int, db: AsyncSession = Depends(get_db)):
    """Player ELO history — no auth required."""
    result = await db.execute(
        select(EloHistory)
        .where(EloHistory.player_id == player_id)
        .order_by(EloHistory.created_at)
    )
    return result.scalars().all()
