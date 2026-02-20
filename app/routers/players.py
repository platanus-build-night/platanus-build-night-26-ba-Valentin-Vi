from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_player, get_db
from app.models.player import Player
from app.schemas.player import PlayerOut, PlayerUpdate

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
