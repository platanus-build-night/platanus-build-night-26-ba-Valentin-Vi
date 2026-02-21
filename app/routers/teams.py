from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.deps import get_current_player, get_db
from app.models.player import Player
from app.models.team import Team
from app.models.team_invite import InviteStatus, TeamInvite
from app.models.team_join_request import JoinRequestStatus, TeamJoinRequest
from app.schemas.team import (
    InviteCreate,
    InviteOut,
    JoinRequestOut,
    TeamCreate,
    TeamLeaderboardOut,
    TeamOut,
)
from app.services.elo import calculate_team_elo

router = APIRouter(tags=["teams"])


# ── Teams ─────────────────────────────────────────────────────────────────────

@router.post("/teams/", response_model=TeamOut, status_code=status.HTTP_201_CREATED)
async def create_team(
    body: TeamCreate,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    team = Team(name=body.name, captain_id=player.id, is_open=body.is_open)
    team.players.append(player)
    db.add(team)
    await db.commit()
    await db.refresh(team)
    result = await db.execute(
        select(Team).where(Team.id == team.id).options(selectinload(Team.players))
    )
    return result.scalar_one()


@router.get("/teams/leaderboard", response_model=list[TeamLeaderboardOut])
async def leaderboard(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Top teams by average player ELO (computed in Python for MVP)."""
    result = await db.execute(
        select(Team).options(selectinload(Team.players))
    )
    teams = result.scalars().all()

    ranked = sorted(
        teams,
        key=lambda t: calculate_team_elo(t.players),
        reverse=True,
    )[:limit]

    return [
        TeamLeaderboardOut(
            id=t.id,
            name=t.name,
            captain_id=t.captain_id,
            is_open=t.is_open,
            player_count=len(t.players),
            avg_elo=calculate_team_elo(t.players),
        )
        for t in ranked
    ]


@router.get("/teams/", response_model=list[TeamOut])
async def list_teams(
    name: str | None = Query(None, description="Filter by name (case-insensitive substring)"),
    db: AsyncSession = Depends(get_db),
):
    """List/search teams. Sorted by average player ELO descending."""
    query = select(Team).options(selectinload(Team.players))
    if name:
        query = query.where(Team.name.ilike(f"%{name}%"))
    result = await db.execute(query)
    teams = result.scalars().all()

    return sorted(teams, key=lambda t: calculate_team_elo(t.players), reverse=True)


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

    target_result = await db.execute(select(Player).where(Player.id == body.player_id))
    target = target_result.scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=404, detail="Player not found")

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


# ── Join Requests ─────────────────────────────────────────────────────────────

@router.post("/teams/{team_id}/join", response_model=JoinRequestOut, status_code=status.HTTP_201_CREATED)
async def join_team(
    team_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    team_result = await db.execute(
        select(Team).where(Team.id == team_id).options(selectinload(Team.players))
    )
    team = team_result.scalar_one_or_none()
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found")
    if not team.is_open:
        raise HTTPException(status_code=403, detail="This team is not accepting join requests")
    if player in team.players:
        raise HTTPException(status_code=409, detail="You are already a member of this team")

    dup = await db.execute(
        select(TeamJoinRequest).where(
            TeamJoinRequest.team_id == team_id,
            TeamJoinRequest.player_id == player.id,
            TeamJoinRequest.status == JoinRequestStatus.PENDING,
        )
    )
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Join request already pending")

    jr = TeamJoinRequest(team_id=team_id, player_id=player.id)
    db.add(jr)
    await db.commit()
    await db.refresh(jr)
    return jr


@router.get("/teams/{team_id}/join-requests", response_model=list[JoinRequestOut])
async def list_join_requests(
    team_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    team_result = await db.execute(select(Team).where(Team.id == team_id))
    team = team_result.scalar_one_or_none()
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found")
    if team.captain_id != player.id:
        raise HTTPException(status_code=403, detail="Only the captain can view join requests")

    result = await db.execute(
        select(TeamJoinRequest).where(
            TeamJoinRequest.team_id == team_id,
            TeamJoinRequest.status == JoinRequestStatus.PENDING,
        )
    )
    return result.scalars().all()


@router.post("/join-requests/{jr_id}/accept", response_model=JoinRequestOut)
async def accept_join_request(
    jr_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    jr = await _get_join_request_for_captain(jr_id, player.id, db)
    jr.status = JoinRequestStatus.ACCEPTED

    # Add player to the team
    applicant_result = await db.execute(select(Player).where(Player.id == jr.player_id))
    applicant = applicant_result.scalar_one()

    team_result = await db.execute(
        select(Team).where(Team.id == jr.team_id).options(selectinload(Team.players))
    )
    team = team_result.scalar_one()
    if applicant not in team.players:
        team.players.append(applicant)

    await db.commit()
    await db.refresh(jr)
    return jr


@router.post("/join-requests/{jr_id}/decline", response_model=JoinRequestOut)
async def decline_join_request(
    jr_id: int,
    player: Player = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    jr = await _get_join_request_for_captain(jr_id, player.id, db)
    jr.status = JoinRequestStatus.DECLINED
    await db.commit()
    await db.refresh(jr)
    return jr


async def _get_join_request_for_captain(
    jr_id: int, player_id: int, db: AsyncSession
) -> TeamJoinRequest:
    result = await db.execute(select(TeamJoinRequest).where(TeamJoinRequest.id == jr_id))
    jr = result.scalar_one_or_none()
    if jr is None:
        raise HTTPException(status_code=404, detail="Join request not found")
    if jr.status != JoinRequestStatus.PENDING:
        raise HTTPException(status_code=409, detail="Join request already resolved")

    team_result = await db.execute(select(Team).where(Team.id == jr.team_id))
    team = team_result.scalar_one()
    if team.captain_id != player_id:
        raise HTTPException(status_code=403, detail="Only the captain can handle join requests")

    return jr
