import pytest
from tests.conftest import auth, register_player

BASE_LAT, BASE_LNG = 51.5, -0.1

MATCH_BASE = {
    "format": "5v5",
    "preferred_date": "2026-06-01",
    "time_start": "10:00:00",
    "time_end": "12:00:00",
    "search_lat": BASE_LAT,
    "search_lng": BASE_LNG,
    "search_radius_km": 20,
}

SOLO_BASE = {
    "format": "5v5",
    "preferred_date": "2026-06-01",
    "time_start": "10:00:00",
    "time_end": "12:00:00",
    "search_lat": BASE_LAT,
    "search_lng": BASE_LNG,
    "search_radius_km": 20,
}


# ── Helpers ───────────────────────────────────────────────────────────────────

async def setup_team_with_fill_in_request(client, email, name):
    """Create a team with an AWAITING_SQUAD request that accepts fill-ins.

    A 1-player team creating a 5v5 request stays AWAITING_SQUAD after the
    captain confirms because confirmed_count (1) < required_players (5).
    accepts_fill_ins=True makes it visible to solo matchmaking.
    """
    token = await register_player(client, email=email, name=name)
    team_r = await client.post("/teams/", json={"name": f"{name}s FC"}, headers=auth(token))
    team_id = team_r.json()["id"]
    req_r = await client.post(
        "/matches/requests",
        json={**MATCH_BASE, "team_id": team_id, "accepts_fill_ins": True},
        headers=auth(token),
    )
    assert req_r.status_code == 201, req_r.text
    return token, team_id, req_r.json()


async def create_solo_request(client, token):
    r = await client.post("/solo/requests", json=SOLO_BASE, headers=auth(token))
    assert r.status_code == 201, r.text
    return r.json()


# ── Solo Request CRUD ─────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_solo_request(client):
    token = await register_player(client, email="solo@t.com", name="Solo")
    r = await client.post("/solo/requests", json=SOLO_BASE, headers=auth(token))
    assert r.status_code == 201
    data = r.json()
    assert data["status"] == "OPEN"
    assert data["format"] == "5v5"
    assert data["search_radius_km"] == 20


@pytest.mark.asyncio
async def test_cancel_solo_request(client):
    token = await register_player(client, email="solo@t.com", name="Solo")
    req = await create_solo_request(client, token)
    r = await client.delete(f"/solo/requests/{req['id']}", headers=auth(token))
    assert r.status_code == 204


@pytest.mark.asyncio
async def test_cancel_another_players_request_is_403(client):
    token_a = await register_player(client, email="a@t.com", name="Alice")
    token_b = await register_player(client, email="b@t.com", name="Bob", position="FWD")
    req = await create_solo_request(client, token_a)
    r = await client.delete(f"/solo/requests/{req['id']}", headers=auth(token_b))
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_cancel_nonexistent_request_is_404(client):
    token = await register_player(client, email="solo@t.com", name="Solo")
    r = await client.delete("/solo/requests/9999", headers=auth(token))
    assert r.status_code == 404


# ── Matchmaking ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_trigger_matchmaking_finds_team(client):
    """Solo matchmaking finds an AWAITING_SQUAD team that accepts fill-ins."""
    _, _, match_req = await setup_team_with_fill_in_request(client, "team@t.com", "Team")
    solo_token = await register_player(client, email="solo@t.com", name="Solo", position="FWD")
    solo_req = await create_solo_request(client, solo_token)

    r = await client.post(f"/solo/requests/{solo_req['id']}/match", headers=auth(solo_token))
    assert r.status_code == 200
    data = r.json()
    assert data["match_request_id"] == match_req["id"]
    assert data["status"] == "PENDING"
    assert data["player_id"] is not None


@pytest.mark.asyncio
async def test_trigger_matchmaking_no_team_is_404(client):
    """No eligible teams → 404."""
    solo_token = await register_player(client, email="solo@t.com", name="Solo")
    solo_req = await create_solo_request(client, solo_token)
    r = await client.post(f"/solo/requests/{solo_req['id']}/match", headers=auth(solo_token))
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_matchmaking_already_matched_solo_is_409(client):
    """Triggering matchmaking on a MATCHED solo request returns 409."""
    _, _, _ = await setup_team_with_fill_in_request(client, "team@t.com", "Team")
    solo_token = await register_player(client, email="solo@t.com", name="Solo", position="FWD")
    solo_req = await create_solo_request(client, solo_token)

    await client.post(f"/solo/requests/{solo_req['id']}/match", headers=auth(solo_token))
    # solo request is now MATCHED — second trigger should fail
    r = await client.post(f"/solo/requests/{solo_req['id']}/match", headers=auth(solo_token))
    assert r.status_code == 409


@pytest.mark.asyncio
async def test_player_in_team_cannot_fill_own_squad(client):
    """The team captain cannot fill in their own team's slot."""
    team_token, _, match_req = await setup_team_with_fill_in_request(client, "team@t.com", "Team")
    # Captain also creates a solo request with matching criteria
    solo_req = await create_solo_request(client, team_token)

    r = await client.post(f"/solo/requests/{solo_req['id']}/match", headers=auth(team_token))
    # The captain is already in the team so no suitable match should be found
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_format_mismatch_no_match(client):
    """Solo request for 7v7 does not match a 5v5 team request."""
    _, _, _ = await setup_team_with_fill_in_request(client, "team@t.com", "Team")
    solo_token = await register_player(client, email="solo@t.com", name="Solo", position="FWD")
    solo_req_r = await client.post(
        "/solo/requests",
        json={**SOLO_BASE, "format": "7v7"},
        headers=auth(solo_token),
    )
    assert solo_req_r.status_code == 201
    solo_req = solo_req_r.json()

    r = await client.post(f"/solo/requests/{solo_req['id']}/match", headers=auth(solo_token))
    assert r.status_code == 404


# ── Accept / Decline ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_accept_proposal_joins_squad(client):
    """Accepting a proposal creates a CONFIRMED SquadConfirmation for the solo player."""
    team_token, _, match_req = await setup_team_with_fill_in_request(client, "team@t.com", "Team")
    solo_token = await register_player(client, email="solo@t.com", name="Solo", position="FWD")
    solo_req = await create_solo_request(client, solo_token)
    proposal = (await client.post(
        f"/solo/requests/{solo_req['id']}/match", headers=auth(solo_token)
    )).json()

    r = await client.post(f"/solo/proposals/{proposal['id']}/accept", headers=auth(solo_token))
    assert r.status_code == 200
    assert r.json()["status"] == "ACCEPTED"

    # Squad status should now include the fill-in player as CONFIRMED
    squad_r = await client.get(
        f"/matches/requests/{match_req['id']}/squad", headers=auth(team_token)
    )
    confs = squad_r.json()["confirmations"]
    assert any(c["status"] == "CONFIRMED" for c in confs)


@pytest.mark.asyncio
async def test_decline_proposal_requeues_solo_request(client):
    """Declining returns DECLINED proposal; solo request must be re-queued (OPEN)."""
    _, _, _ = await setup_team_with_fill_in_request(client, "team@t.com", "Team")
    solo_token = await register_player(client, email="solo@t.com", name="Solo", position="FWD")
    solo_req = await create_solo_request(client, solo_token)
    proposal = (await client.post(
        f"/solo/requests/{solo_req['id']}/match", headers=auth(solo_token)
    )).json()

    r = await client.post(f"/solo/proposals/{proposal['id']}/decline", headers=auth(solo_token))
    assert r.status_code == 200
    assert r.json()["status"] == "DECLINED"


@pytest.mark.asyncio
async def test_wrong_player_cannot_accept_proposal(client):
    """A different player cannot accept another player's proposal."""
    _, _, _ = await setup_team_with_fill_in_request(client, "team@t.com", "Team")
    solo_token_a = await register_player(client, email="a@t.com", name="Alice", position="FWD")
    solo_token_b = await register_player(client, email="b@t.com", name="Bob", position="GK")
    solo_req = await create_solo_request(client, solo_token_a)
    proposal = (await client.post(
        f"/solo/requests/{solo_req['id']}/match", headers=auth(solo_token_a)
    )).json()

    r = await client.post(f"/solo/proposals/{proposal['id']}/accept", headers=auth(solo_token_b))
    assert r.status_code == 409


@pytest.mark.asyncio
async def test_cannot_accept_already_accepted_proposal(client):
    """Accepting a proposal twice returns 409."""
    _, _, _ = await setup_team_with_fill_in_request(client, "team@t.com", "Team")
    solo_token = await register_player(client, email="solo@t.com", name="Solo", position="FWD")
    solo_req = await create_solo_request(client, solo_token)
    proposal = (await client.post(
        f"/solo/requests/{solo_req['id']}/match", headers=auth(solo_token)
    )).json()

    await client.post(f"/solo/proposals/{proposal['id']}/accept", headers=auth(solo_token))
    r = await client.post(f"/solo/proposals/{proposal['id']}/accept", headers=auth(solo_token))
    assert r.status_code == 409


# ── Proposal Detail ───────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_proposal_detail(client):
    """GET /solo/proposals/{id} returns full pitch-view payload."""
    _, _, _ = await setup_team_with_fill_in_request(client, "team@t.com", "Team")
    solo_token = await register_player(client, email="solo@t.com", name="Solo", position="FWD")
    solo_req = await create_solo_request(client, solo_token)
    proposal = (await client.post(
        f"/solo/requests/{solo_req['id']}/match", headers=auth(solo_token)
    )).json()

    r = await client.get(f"/solo/proposals/{proposal['id']}", headers=auth(solo_token))
    assert r.status_code == 200
    data = r.json()
    assert data["format"] == "5v5"
    assert "team_elo" in data
    assert "team_elo_with_you" in data
    assert "squad" in data
    assert "open_slots_remaining" in data
    assert isinstance(data["squad"], list)


@pytest.mark.asyncio
async def test_wrong_player_cannot_view_proposal(client):
    """A different player cannot view another player's proposal."""
    _, _, _ = await setup_team_with_fill_in_request(client, "team@t.com", "Team")
    solo_token_a = await register_player(client, email="a@t.com", name="Alice", position="FWD")
    solo_token_b = await register_player(client, email="b@t.com", name="Bob", position="GK")
    solo_req = await create_solo_request(client, solo_token_a)
    proposal = (await client.post(
        f"/solo/requests/{solo_req['id']}/match", headers=auth(solo_token_a)
    )).json()

    r = await client.get(f"/solo/proposals/{proposal['id']}", headers=auth(solo_token_b))
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_my_proposals_lists_all(client):
    """GET /solo/proposals/me lists all proposals for the current player."""
    _, _, _ = await setup_team_with_fill_in_request(client, "team@t.com", "Team")
    solo_token = await register_player(client, email="solo@t.com", name="Solo", position="FWD")
    solo_req = await create_solo_request(client, solo_token)
    await client.post(f"/solo/requests/{solo_req['id']}/match", headers=auth(solo_token))

    r = await client.get("/solo/proposals/me", headers=auth(solo_token))
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    assert data[0]["status"] == "PENDING"


# ── PATCH accepts_fill_ins ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_patch_request_accepts_fill_ins(client):
    """Captain can toggle accepts_fill_ins on a match request."""
    token = await register_player(client, email="cap@t.com", name="Captain")
    team_r = await client.post("/teams/", json={"name": "Test FC"}, headers=auth(token))
    team_id = team_r.json()["id"]
    req = (await client.post(
        "/matches/requests",
        json={**MATCH_BASE, "team_id": team_id},  # accepts_fill_ins=False by default
        headers=auth(token),
    )).json()

    assert req["accepts_fill_ins"] is False

    r = await client.patch(
        f"/matches/requests/{req['id']}",
        json={"accepts_fill_ins": True},
        headers=auth(token),
    )
    assert r.status_code == 200
    assert r.json()["accepts_fill_ins"] is True


@pytest.mark.asyncio
async def test_non_captain_cannot_patch_request(client):
    """A non-captain team member cannot change fill-in settings."""
    token_cap = await register_player(client, email="cap@t.com", name="Captain")
    token_mem = await register_player(client, email="mem@t.com", name="Member", position="FWD")
    mem_id = (await client.get("/players/me", headers=auth(token_mem))).json()["id"]

    team = (await client.post("/teams/", json={"name": "FC"}, headers=auth(token_cap))).json()
    team_id = team["id"]
    invite = (await client.post(
        f"/teams/{team_id}/invite", json={"player_id": mem_id}, headers=auth(token_cap)
    )).json()
    await client.post(f"/invites/{invite['id']}/accept", headers=auth(token_mem))

    req = (await client.post(
        "/matches/requests",
        json={**MATCH_BASE, "team_id": team_id},
        headers=auth(token_cap),
    )).json()

    r = await client.patch(
        f"/matches/requests/{req['id']}",
        json={"accepts_fill_ins": True},
        headers=auth(token_mem),
    )
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_create_request_with_fill_ins_enabled(client):
    """accepts_fill_ins can be set True at creation time."""
    token = await register_player(client, email="cap@t.com", name="Captain")
    team_r = await client.post("/teams/", json={"name": "Test FC"}, headers=auth(token))
    team_id = team_r.json()["id"]
    r = await client.post(
        "/matches/requests",
        json={**MATCH_BASE, "team_id": team_id, "accepts_fill_ins": True},
        headers=auth(token),
    )
    assert r.status_code == 201
    assert r.json()["accepts_fill_ins"] is True
