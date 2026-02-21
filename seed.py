#!/usr/bin/env python3
"""
Seed script — wipes and repopulates sportify.db with realistic mock data.

Run from project root:
    python seed.py

All accounts use password: password123
"""

import asyncio
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.models  # noqa: F401 — registers all models
from app.database import Base
from app.models.elo_history import EloHistory
from app.models.field import Field
from app.models.field_owner import FieldOwner
from app.models.fill_in_proposal import FillInProposal, ProposalStatus
from app.models.match import Match, MatchStatus
from app.models.match_request import MatchFormat, MatchRequest, RequestStatus
from app.models.no_show_record import NoShowRecord
from app.models.player import Player, Position
from app.models.solo_lookup_request import SoloLookupRequest, SoloStatus
from app.models.squad_confirmation import SquadConfirmation, SquadStatus
from app.models.team import Team, team_players
from app.models.team_invite import TeamInvite, InviteStatus
from app.models.team_join_request import TeamJoinRequest, JoinRequestStatus
from app.models.user import User, UserType
from app.services.auth import hash_password
from app.services.elo import calculate_team_elo

DATABASE_URL = "sqlite+aiosqlite:///./sportify.db"


async def seed() -> None:
    engine = create_async_engine(DATABASE_URL)

    # Drop and recreate all tables for a clean slate
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, expire_on_commit=False)

    async with Session() as db:
        pw = hash_password("password123")

        # ── Users ─────────────────────────────────────────────────────────────
        u_alice   = User(email="alice@sportify.com",   hashed_password=pw, user_type=UserType.PLAYER)
        u_bob     = User(email="bob@sportify.com",     hashed_password=pw, user_type=UserType.PLAYER)
        u_charlie = User(email="charlie@sportify.com", hashed_password=pw, user_type=UserType.PLAYER)
        u_dave    = User(email="dave@sportify.com",    hashed_password=pw, user_type=UserType.PLAYER)
        u_eve     = User(email="eve@sportify.com",     hashed_password=pw, user_type=UserType.PLAYER)
        u_frank   = User(email="frank@sportify.com",   hashed_password=pw, user_type=UserType.PLAYER)
        u_grace   = User(email="grace@sportify.com",   hashed_password=pw, user_type=UserType.PLAYER)
        u_harry   = User(email="harry@sportify.com",   hashed_password=pw, user_type=UserType.PLAYER)
        u_ivan    = User(email="ivan@sportify.com",    hashed_password=pw, user_type=UserType.PLAYER)
        u_julia   = User(email="julia@sportify.com",   hashed_password=pw, user_type=UserType.PLAYER)
        u_owen    = User(email="owen@sportify.com",    hashed_password=pw, user_type=UserType.FIELD_OWNER)
        u_paula   = User(email="paula@sportify.com",   hashed_password=pw, user_type=UserType.FIELD_OWNER)

        db.add_all([u_alice, u_bob, u_charlie, u_dave, u_eve, u_frank,
                    u_grace, u_harry, u_ivan, u_julia, u_owen, u_paula])
        await db.commit()

        # ── Players ───────────────────────────────────────────────────────────
        p_alice   = Player(user_id=u_alice.id,   name="Alice",   position=Position.GK,  elo_rating=1050.0, matches_played=8)
        p_bob     = Player(user_id=u_bob.id,     name="Bob",     position=Position.DEF, elo_rating=980.0,  matches_played=6)
        p_charlie = Player(user_id=u_charlie.id, name="Charlie", position=Position.MID, elo_rating=1100.0, matches_played=10)
        p_dave    = Player(user_id=u_dave.id,    name="Dave",    position=Position.FWD, elo_rating=1020.0, matches_played=7)
        p_eve     = Player(user_id=u_eve.id,     name="Eve",     position=Position.GK,  elo_rating=1080.0, matches_played=9)
        p_frank   = Player(user_id=u_frank.id,   name="Frank",   position=Position.DEF, elo_rating=950.0,  matches_played=5)
        p_grace   = Player(user_id=u_grace.id,   name="Grace",   position=Position.MID, elo_rating=1150.0, matches_played=12)
        p_harry   = Player(user_id=u_harry.id,   name="Harry",   position=Position.FWD, elo_rating=990.0,  matches_played=6)
        p_ivan    = Player(user_id=u_ivan.id,    name="Ivan",    position=Position.MID, elo_rating=1030.0, matches_played=3)
        p_julia   = Player(user_id=u_julia.id,   name="Julia",   position=Position.FWD, elo_rating=1070.0, matches_played=4)

        db.add_all([p_alice, p_bob, p_charlie, p_dave, p_eve,
                    p_frank, p_grace, p_harry, p_ivan, p_julia])
        await db.commit()

        # ── Field owners ──────────────────────────────────────────────────────
        fo_owen  = FieldOwner(user_id=u_owen.id,  name="Owen")
        fo_paula = FieldOwner(user_id=u_paula.id, name="Paula")
        db.add_all([fo_owen, fo_paula])
        await db.commit()

        # ── Teams ─────────────────────────────────────────────────────────────
        t_north = Team(name="North London FC",    captain_id=p_alice.id, is_open=True)
        t_south = Team(name="South Side United",  captain_id=p_eve.id,   is_open=True)
        db.add_all([t_north, t_south])
        await db.commit()

        # Populate team membership via the junction table directly
        await db.execute(insert(team_players).values([
            {"team_id": t_north.id, "player_id": p_alice.id},
            {"team_id": t_north.id, "player_id": p_bob.id},
            {"team_id": t_north.id, "player_id": p_charlie.id},
            {"team_id": t_north.id, "player_id": p_dave.id},
            {"team_id": t_south.id, "player_id": p_eve.id},
            {"team_id": t_south.id, "player_id": p_frank.id},
            {"team_id": t_south.id, "player_id": p_grace.id},
            {"team_id": t_south.id, "player_id": p_harry.id},
        ]))
        await db.commit()

        # ── 13 extra single-player teams to populate the leaderboard ─────────
        extra_specs = [
            # (email, display_name, position, elo, team_name)
            ("xander@sportify.com",  "Xander",   Position.GK,  1420.0, "Xander's Warriors"),
            ("sara2@sportify.com",   "Sara K",   Position.GK,  1358.0, "The Supremes FC"),
            ("liam@sportify.com",    "Liam",     Position.FWD, 1312.0, "Eastside Eagles"),
            ("mia@sportify.com",     "Mia",      Position.DEF, 1258.0, "West End Wanderers"),
            ("noah@sportify.com",    "Noah",     Position.MID, 1203.0, "Northern Lights FC"),
            ("olivia@sportify.com",  "Olivia",   Position.GK,  1154.0, "South Coast Stars"),
            ("peter@sportify.com",   "Peter",    Position.FWD, 1107.0, "Midfield Masters"),
            ("quinn@sportify.com",   "Quinn",    Position.DEF, 1063.0, "Goal Rush United"),
            ("ryan@sportify.com",    "Ryan",     Position.MID, 1014.0, "Parkside Athletic"),
            ("tom@sportify.com",     "Tom",      Position.GK,   971.0, "Sunday League SC"),
            ("uma@sportify.com",     "Uma",      Position.FWD,  929.0, "Riverside Rovers"),
            ("victor@sportify.com",  "Victor",   Position.DEF,  884.0, "Lower League Lions"),
            ("wendy@sportify.com",   "Wendy",    Position.MID,  842.0, "Relegation FC"),
        ]

        extra_users = [
            User(email=e, hashed_password=pw, user_type=UserType.PLAYER)
            for e, *_ in extra_specs
        ]
        db.add_all(extra_users)
        await db.commit()

        extra_players = []
        for i, (_, name, pos, elo, _team) in enumerate(extra_specs):
            p = Player(user_id=extra_users[i].id, name=name, position=pos,
                       elo_rating=elo, matches_played=0)
            db.add(p)
            extra_players.append(p)
        await db.commit()

        extra_teams = []
        for i, (*_, team_name) in enumerate(extra_specs):
            t = Team(name=team_name, captain_id=extra_players[i].id, is_open=True)
            db.add(t)
            extra_teams.append((t, extra_players[i]))
        await db.commit()

        for t, p in extra_teams:
            await db.execute(insert(team_players).values({"team_id": t.id, "player_id": p.id}))
        await db.commit()

        # ── Team invite: North invites Ivan (pending) ─────────────────────────
        invite = TeamInvite(
            team_id=t_north.id,
            inviter_id=p_alice.id,
            invited_player_id=p_ivan.id,
            status=InviteStatus.PENDING,
        )
        db.add(invite)

        # ── Team join request: Julia wants to join South (pending) ────────────
        join_req = TeamJoinRequest(
            team_id=t_south.id,
            player_id=p_julia.id,
            status=JoinRequestStatus.PENDING,
        )
        db.add(join_req)
        await db.commit()

        # ── Fields ────────────────────────────────────────────────────────────
        f_hackney = Field(
            owner_id=fo_owen.id,
            name="Hackney Marshes",
            description="Iconic outdoor pitches in East London",
            address="Homerton Rd, Hackney, London E9 5PF",
            latitude=51.5516, longitude=-0.0280,
            is_active=True,
            price_per_match=10.0,
            available_formats='["5v5", "7v7", "11v11"]',
        )
        f_victoria = Field(
            owner_id=fo_paula.id,
            name="Victoria Park 5-a-Side",
            description="Premium 3G astroturf pitches",
            address="Grove Rd, Bow, London E3 5TB",
            latitude=51.5362, longitude=-0.0367,
            is_active=True,
            price_per_match=12.0,
            available_formats='["5v5", "7v7"]',
        )
        db.add_all([f_hackney, f_victoria])
        await db.commit()

        # ── Historical match: North 3–1 South (15 Jan 2026, played) ──────────
        mr_hist_north = MatchRequest(
            team_id=t_north.id,
            format=MatchFormat.V5,
            preferred_date=date(2026, 1, 15),
            time_start=time(10, 0), time_end=time(12, 0),
            search_lat=51.5516, search_lng=-0.0280,
            search_radius_km=10,
            status=RequestStatus.MATCHED,
            confirmed_squad_elo=calculate_team_elo([p_alice, p_bob, p_charlie, p_dave]),
            required_players=5,
            accepts_fill_ins=False,
        )
        mr_hist_south = MatchRequest(
            team_id=t_south.id,
            format=MatchFormat.V5,
            preferred_date=date(2026, 1, 15),
            time_start=time(10, 0), time_end=time(12, 0),
            search_lat=51.5362, search_lng=-0.0367,
            search_radius_km=10,
            status=RequestStatus.MATCHED,
            confirmed_squad_elo=calculate_team_elo([p_eve, p_frank, p_grace, p_harry]),
            required_players=5,
            accepts_fill_ins=False,
        )
        db.add_all([mr_hist_north, mr_hist_south])
        await db.commit()

        m_past = Match(
            request_a_id=mr_hist_north.id, request_b_id=mr_hist_south.id,
            team_a_id=t_north.id,          team_b_id=t_south.id,
            field_id=f_hackney.id,
            scheduled_date=date(2026, 1, 15),
            scheduled_time=time(10, 0),
            status=MatchStatus.PLAYED,
            score_a=3, score_b=1,
            elo_applied=True,
        )
        db.add(m_past)
        await db.commit()

        # ELO history — North won, so their ratings went up
        # Current ELO = elo_before + delta (delta positive for winners)
        elo_changes = [
            (p_alice,   +18.5),
            (p_bob,     +15.2),
            (p_charlie, +20.1),
            (p_dave,    +16.8),
            (p_eve,     -12.3),
            (p_frank,   -10.1),
            (p_grace,   -14.7),
            (p_harry,   -11.5),
        ]
        for player, delta in elo_changes:
            db.add(EloHistory(
                player_id=player.id,
                match_id=m_past.id,
                elo_before=round(player.elo_rating - delta, 1),
                elo_after=player.elo_rating,
                delta=round(delta, 1),
            ))
        await db.commit()

        # No-show record: Frank failed to show for an earlier match
        db.add(NoShowRecord(
            player_id=p_frank.id,
            match_id=m_past.id,
            penalty_applied=50.0,
        ))
        await db.commit()

        # ── Upcoming match: North vs South scheduled (8 Mar 2026) ────────────
        mr_sched_north = MatchRequest(
            team_id=t_north.id,
            format=MatchFormat.V5,
            preferred_date=date(2026, 3, 8),
            time_start=time(14, 0), time_end=time(16, 0),
            search_lat=51.5516, search_lng=-0.0280,
            search_radius_km=10,
            status=RequestStatus.MATCHED,
            confirmed_squad_elo=calculate_team_elo([p_alice, p_bob, p_charlie, p_dave]),
            required_players=5,
            accepts_fill_ins=False,
        )
        mr_sched_south = MatchRequest(
            team_id=t_south.id,
            format=MatchFormat.V5,
            preferred_date=date(2026, 3, 8),
            time_start=time(14, 0), time_end=time(16, 0),
            search_lat=51.5362, search_lng=-0.0367,
            search_radius_km=10,
            status=RequestStatus.MATCHED,
            confirmed_squad_elo=calculate_team_elo([p_eve, p_frank, p_grace, p_harry]),
            required_players=5,
            accepts_fill_ins=False,
        )
        db.add_all([mr_sched_north, mr_sched_south])
        await db.commit()

        m_upcoming = Match(
            request_a_id=mr_sched_north.id, request_b_id=mr_sched_south.id,
            team_a_id=t_north.id,           team_b_id=t_south.id,
            field_id=f_victoria.id,
            scheduled_date=date(2026, 3, 8),
            scheduled_time=time(14, 0),
            status=MatchStatus.PROPOSED,
            score_a=None, score_b=None,
            elo_applied=False,
        )
        db.add(m_upcoming)
        await db.commit()

        # ── Two more PROPOSED matches (different dates / formats) ─────────────
        mr_p2_north = MatchRequest(
            team_id=t_north.id, format=MatchFormat.V7,
            preferred_date=date(2026, 3, 22),
            time_start=time(11, 0), time_end=time(13, 0),
            search_lat=51.5516, search_lng=-0.0280, search_radius_km=10,
            status=RequestStatus.MATCHED,
            confirmed_squad_elo=calculate_team_elo([p_alice, p_bob, p_charlie, p_dave]),
            required_players=7, accepts_fill_ins=False,
        )
        mr_p2_south = MatchRequest(
            team_id=t_south.id, format=MatchFormat.V7,
            preferred_date=date(2026, 3, 22),
            time_start=time(11, 0), time_end=time(13, 0),
            search_lat=51.5362, search_lng=-0.0367, search_radius_km=10,
            status=RequestStatus.MATCHED,
            confirmed_squad_elo=calculate_team_elo([p_eve, p_frank, p_grace, p_harry]),
            required_players=7, accepts_fill_ins=False,
        )
        db.add_all([mr_p2_north, mr_p2_south])
        await db.commit()

        m_proposed2 = Match(
            request_a_id=mr_p2_north.id, request_b_id=mr_p2_south.id,
            team_a_id=t_north.id,         team_b_id=t_south.id,
            field_id=f_hackney.id,
            scheduled_date=date(2026, 3, 22),
            scheduled_time=time(11, 0),
            status=MatchStatus.PROPOSED,
            score_a=None, score_b=None, elo_applied=False,
        )
        db.add(m_proposed2)
        await db.commit()

        mr_p3_north = MatchRequest(
            team_id=t_north.id, format=MatchFormat.V5,
            preferred_date=date(2026, 4, 12),
            time_start=time(18, 0), time_end=time(20, 0),
            search_lat=51.5516, search_lng=-0.0280, search_radius_km=10,
            status=RequestStatus.MATCHED,
            confirmed_squad_elo=calculate_team_elo([p_alice, p_bob, p_charlie, p_dave]),
            required_players=5, accepts_fill_ins=False,
        )
        mr_p3_south = MatchRequest(
            team_id=t_south.id, format=MatchFormat.V5,
            preferred_date=date(2026, 4, 12),
            time_start=time(18, 0), time_end=time(20, 0),
            search_lat=51.5362, search_lng=-0.0367, search_radius_km=10,
            status=RequestStatus.MATCHED,
            confirmed_squad_elo=calculate_team_elo([p_eve, p_frank, p_grace, p_harry]),
            required_players=5, accepts_fill_ins=False,
        )
        db.add_all([mr_p3_north, mr_p3_south])
        await db.commit()

        m_proposed3 = Match(
            request_a_id=mr_p3_north.id, request_b_id=mr_p3_south.id,
            team_a_id=t_north.id,         team_b_id=t_south.id,
            field_id=f_victoria.id,
            scheduled_date=date(2026, 4, 12),
            scheduled_time=time(18, 0),
            status=MatchStatus.PROPOSED,
            score_a=None, score_b=None, elo_applied=False,
        )
        db.add(m_proposed3)
        await db.commit()

        # ── Live AWAITING_SQUAD request: North looking for fill-ins ───────────
        # 4-player team + accepts_fill_ins=True → stays AWAITING_SQUAD until
        # confirmed_count reaches required_players (5). Ivan can fill this slot.
        mr_live = MatchRequest(
            team_id=t_north.id,
            format=MatchFormat.V5,
            preferred_date=date(2026, 4, 5),
            time_start=time(10, 0), time_end=time(12, 0),
            search_lat=51.5516, search_lng=-0.0280,
            search_radius_km=15,
            status=RequestStatus.AWAITING_SQUAD,
            required_players=5,
            accepts_fill_ins=True,
        )
        db.add(mr_live)
        await db.commit()

        # Alice and Bob confirmed; Charlie and Dave still pending
        db.add_all([
            SquadConfirmation(match_request_id=mr_live.id, player_id=p_alice.id,   status=SquadStatus.CONFIRMED),
            SquadConfirmation(match_request_id=mr_live.id, player_id=p_bob.id,     status=SquadStatus.CONFIRMED),
            SquadConfirmation(match_request_id=mr_live.id, player_id=p_charlie.id, status=SquadStatus.PENDING),
            SquadConfirmation(match_request_id=mr_live.id, player_id=p_dave.id,    status=SquadStatus.PENDING),
        ])
        await db.commit()

        # ── Solo lookup requests ───────────────────────────────────────────────
        # Ivan — MATCHED (has a pending proposal below)
        sl_ivan = SoloLookupRequest(
            player_id=p_ivan.id,
            format=MatchFormat.V5,
            preferred_date=date(2026, 4, 5),
            time_start=time(9, 0), time_end=time(13, 0),
            search_lat=51.5480, search_lng=-0.0310,
            search_radius_km=10,
            status=SoloStatus.MATCHED,
        )
        # Julia — OPEN (looking, no match yet)
        sl_julia = SoloLookupRequest(
            player_id=p_julia.id,
            format=MatchFormat.V5,
            preferred_date=date(2026, 4, 5),
            time_start=time(9, 0), time_end=time(13, 0),
            search_lat=51.5340, search_lng=-0.0380,
            search_radius_km=12,
            status=SoloStatus.OPEN,
        )
        db.add_all([sl_ivan, sl_julia])
        await db.commit()

        # ── Fill-in proposal: Ivan → North London FC (pending, 24 h TTL) ──────
        team_elo_now = calculate_team_elo([p_alice, p_bob])  # only the confirmed members
        team_elo_with_ivan = calculate_team_elo([p_alice, p_bob, p_ivan])

        proposal = FillInProposal(
            solo_request_id=sl_ivan.id,
            match_request_id=mr_live.id,
            team_id=t_north.id,
            player_id=p_ivan.id,
            elo_snapshot_team=team_elo_now,
            status=ProposalStatus.PENDING,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        )
        db.add(proposal)
        await db.commit()

        # ── Print summary ──────────────────────────────────────────────────────
        print()
        print("✅  Seed complete — sportify.db is ready")
        print()
        print("━" * 58)
        print("  All accounts use password: password123")
        print("━" * 58)
        print()
        print("PLAYERS")
        rows = [
            ("alice@sportify.com",   "GK",  "North London FC",   "captain", 1050),
            ("bob@sportify.com",     "DEF", "North London FC",   "",        980),
            ("charlie@sportify.com", "MID", "North London FC",   "",        1100),
            ("dave@sportify.com",    "FWD", "North London FC",   "",        1020),
            ("eve@sportify.com",     "GK",  "South Side United", "captain", 1080),
            ("frank@sportify.com",   "DEF", "South Side United", "",        950),
            ("grace@sportify.com",   "MID", "South Side United", "",        1150),
            ("harry@sportify.com",   "FWD", "South Side United", "",        990),
            ("ivan@sportify.com",    "MID", "solo — has PENDING proposal", "", 1030),
            ("julia@sportify.com",   "FWD", "solo — OPEN request",         "", 1070),
        ]
        for email, pos, team, role, elo in rows:
            tag = f" ({role})" if role else ""
            print(f"  {email:<28} {pos:<4} {team}{tag}  ELO {elo}")

        print()
        print("FIELD OWNERS")
        print("  owen@sportify.com            Hackney Marshes (£10)")
        print("  paula@sportify.com           Victoria Park 5-a-Side (£12)")
        print()
        print("SEEDED DATA")
        print(f"  Teams:           North London FC (id {t_north.id}), South Side United (id {t_south.id})")
        print(f"  Fields:          Hackney Marshes (id {f_hackney.id}), Victoria Park (id {f_victoria.id})")
        print(f"  Matches:         1 played (North 3-1 South), 3 proposed (8 Mar · 22 Mar · 12 Apr)")
        print(f"  Live request:    North AWAITING_SQUAD, fill-ins open (id {mr_live.id})")
        print(f"  Pending proposal id {proposal.id}: Ivan → North London FC (expires in 24 h)")
        print()
        print("QUICK TEST PATHS")
        print("  Team matchmaking: log in as alice → Matches → Find Match → select team")
        print("  Solo fill-in:     log in as ivan  → /solo/proposals/" + str(proposal.id))
        print()

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
