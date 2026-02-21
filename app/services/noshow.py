from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.match import Match
from app.models.no_show_record import NoShowRecord
from app.models.player import Player

NO_SHOW_WINDOW_DAYS = 30
BAN_THRESHOLD = 3
BAN_DURATION_DAYS = 14
NO_SHOW_ELO_PENALTY = 50.0
ELO_FLOOR = 100.0


async def record_no_show(
    match_id: int, player_id: int, db: AsyncSession
) -> NoShowRecord:
    """
    Record a no-show for a player in a match.
    Applies ELO penalty and bans player if they hit the threshold within the window.
    """
    match_result = await db.execute(select(Match).where(Match.id == match_id))
    match = match_result.scalar_one_or_none()
    if match is None:
        raise ValueError("Match not found")

    player_result = await db.execute(select(Player).where(Player.id == player_id))
    player = player_result.scalar_one_or_none()
    if player is None:
        raise ValueError("Player not found")

    penalty = min(NO_SHOW_ELO_PENALTY, max(0.0, player.elo_rating - ELO_FLOOR))
    player.elo_rating -= penalty
    player.no_show_count += 1

    record = NoShowRecord(
        player_id=player_id,
        match_id=match_id,
        penalty_applied=penalty,
    )
    db.add(record)

    # Count no-shows in the rolling window (not including the new one yet)
    window_start = datetime.now(timezone.utc) - timedelta(days=NO_SHOW_WINDOW_DAYS)
    recent_result = await db.execute(
        select(NoShowRecord).where(
            NoShowRecord.player_id == player_id,
            NoShowRecord.created_at >= window_start,
        )
    )
    recent_count = len(recent_result.scalars().all())

    # +1 for the record being added right now
    if recent_count + 1 >= BAN_THRESHOLD:
        player.is_banned = True
        player.ban_until = datetime.now(timezone.utc) + timedelta(days=BAN_DURATION_DAYS)

    await db.commit()
    await db.refresh(record)
    return record


async def check_ban_expiry(player: Player, db: AsyncSession) -> Player:
    """Lift a ban if its expiry has passed."""
    if player.is_banned and player.ban_until:
        now = datetime.now(timezone.utc)
        ban_until_aware = player.ban_until.replace(tzinfo=timezone.utc)
        if ban_until_aware <= now:
            player.is_banned = False
            player.ban_until = None
            await db.commit()
            await db.refresh(player)
    return player
