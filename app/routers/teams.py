from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.deps import get_current_player, get_db
from app.models.player import Player
from app.models.team import Team
from app.models.team_invite import InviteStatus, TeamInvite
from app.schemas.team import InviteCreate, InviteOut, TeamCreate, TeamOut

router = APIRouter(tags=["teams"])


# ── Teams ─────────────────────────────────────────────────────────────────────

@router.post("/teams/", response_model=TeamOut, status_code=status.HTTP_201_CREATED)
async def create_team(
    body: TeamCreate,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    team = Team(name=body.name, captain_id=player.id)
    team.players.append(player)
    db.add(team)
    await db.commit()
    await db.refresh(team)
    # reload with players
    result = await db.execute(
        select(Team).where(Team.id == team.id).options(selectinload(Team.players))
    )
    return result.scalar_one()


@router.get("/teams/{team_id}", response_model=TeamOut)
async def get_team(team_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Team).where(Team.id == team_id).options(selectinload(Team.players))
    )
    team = result.scalar_one_or_none()
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found")
    return team


# ── Invites ───────────────────────────────────────────────────────────────────

@router.post("/teams/{team_id}/invite", response_model=InviteOut, status_code=status.HTTP_201_CREATED)
async def send_invite(
    team_id: int,
    body: InviteCreate,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Team).where(Team.id == team_id))
    team = result.scalar_one_or_none()
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found")
    if team.captain_id != player.id:
        raise HTTPException(status_code=403, detail="Only the captain can send invites")

    # Check target player exists
    target_result = await db.execute(select(Player).where(Player.id == body.player_id))
    target = target_result.scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=404, detail="Player not found")

    # Avoid duplicate pending invite
    dup = await db.execute(
        select(TeamInvite).where(
            TeamInvite.team_id == team_id,
            TeamInvite.invited_player_id == body.player_id,
            TeamInvite.status == InviteStatus.PENDING,
        )
    )
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Invite already pending")

    invite = TeamInvite(
        team_id=team_id,
        inviter_id=player.id,
        invited_player_id=body.player_id,
    )
    db.add(invite)
    await db.commit()
    await db.refresh(invite)
    return invite


@router.get("/players/me/invites", response_model=list[InviteOut])
async def my_invites(player: Player = Depends(get_current_player), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(TeamInvite).where(
            TeamInvite.invited_player_id == player.id,
            TeamInvite.status == InviteStatus.PENDING,
        )
    )
    return result.scalars().all()


@router.post("/invites/{invite_id}/accept", response_model=InviteOut)
async def accept_invite(
    invite_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    invite = await _get_invite_for_player(invite_id, player.id, db)
    invite.status = InviteStatus.ACCEPTED

    # Add player to team
    team_result = await db.execute(
        select(Team).where(Team.id == invite.team_id).options(selectinload(Team.players))
    )
    team = team_result.scalar_one()
    if player not in team.players:
        team.players.append(player)

    await db.commit()
    await db.refresh(invite)
    return invite


@router.post("/invites/{invite_id}/decline", response_model=InviteOut)
async def decline_invite(
    invite_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    invite = await _get_invite_for_player(invite_id, player.id, db)
    invite.status = InviteStatus.DECLINED
    await db.commit()
    await db.refresh(invite)
    return invite


async def _get_invite_for_player(invite_id: int, player_id: int, db: AsyncSession) -> TeamInvite:
    result = await db.execute(select(TeamInvite).where(TeamInvite.id == invite_id))
    invite = result.scalar_one_or_none()
    if invite is None:
        raise HTTPException(status_code=404, detail="Invite not found")
    if invite.invited_player_id != player_id:
        raise HTTPException(status_code=403, detail="Not your invite")
    if invite.status != InviteStatus.PENDING:
        raise HTTPException(status_code=409, detail="Invite already resolved")
    return invite
