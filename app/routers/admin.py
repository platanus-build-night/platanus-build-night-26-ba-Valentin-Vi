from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.deps import get_db
from app.schemas.elo_history import EloHistoryOut  # re-use for response shape
from app.services.noshow import record_no_show

router = APIRouter(prefix="/admin", tags=["admin"])


async def _verify_admin_key(x_admin_key: str = Header(...)) -> None:
    if not settings.ADMIN_SECRET_KEY or x_admin_key != settings.ADMIN_SECRET_KEY:
        raise HTTPException(status_code=403, detail="Invalid or missing admin key")


@router.post("/matches/{match_id}/no-show/{player_id}")
async def admin_record_no_show(
    match_id: int,
    player_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(_verify_admin_key),
):
    """Record a no-show for a player. Applies ELO penalty and may trigger a ban."""
    try:
        record = await record_no_show(match_id, player_id, db)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return {
        "id": record.id,
        "player_id": record.player_id,
        "match_id": record.match_id,
        "penalty_applied": record.penalty_applied,
    }
