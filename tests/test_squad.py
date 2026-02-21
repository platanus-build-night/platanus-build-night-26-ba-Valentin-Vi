import pytest
from tests.conftest import auth, register_player

BASE_LAT, BASE_LNG = 51.5, -0.1

REQUEST_BASE = {
    "format": "5v5",
    "preferred_date": "2026-06-01",
    "time_start": "10:00:00",
    "time_end": "12:00:00",
    "search_lat": BASE_LAT,
    "search_lng": BASE_LNG,
    "search_radius_km": 20,
}


async def setup_team_with_request(client, email, name):
    """Create a player, team, and match request. Returns (token, team_id, request)."""
    token = await register_player(client, email=email, name=name)
    team_r = await client.post("/teams/", json={"name": f"{name}s FC"}, headers=auth(token))
    team_id = team_r.json()["id"]
    req_r = await client.post(
        "/matches/requests",
        json={**REQUEST_BASE, "team_id": team_id},
        headers=auth(token),
    )
    return token, team_id, req_r.json()


@pytest.mark.asyncio
async def test_create_request_starts_awaiting_squad(client):
    token, team_id, req = await setup_team_with_request(client, "a@t.com", "Alpha")
    assert req["status"] == "AWAITING_SQUAD"


@pytest.mark.asyncio
async def test_squad_status_has_pending_slot(client):
    token, team_id, req = await setup_team_with_request(client, "a@t.com", "Alpha")
    r = await client.get(f"/matches/requests/{req['id']}/squad", headers=auth(token))
    assert r.status_code == 200
    data = r.json()
    assert data["request_id"] == req["id"]
    assert len(data["confirmations"]) == 1
    assert data["confirmations"][0]["status"] == "PENDING"


@pytest.mark.asyncio
async def test_confirm_locks_single_player_squad(client):
    """Single-player team: confirm → request becomes OPEN immediately."""
    token, team_id, req = await setup_team_with_request(client, "a@t.com", "Alpha")

    r = await client.post(
        f"/matches/requests/{req['id']}/squad/confirm", headers=auth(token)
    )
    assert r.status_code == 200
    assert r.json()["status"] == "CONFIRMED"

    # Request should now be OPEN
    me_reqs = (await client.get("/matches/requests/me", headers=auth(token))).json()
    assert any(rq["id"] == req["id"] and rq["status"] == "OPEN" for rq in me_reqs)


@pytest.mark.asyncio
async def test_confirmed_squad_elo_set_on_lock(client):
    token, team_id, req = await setup_team_with_request(client, "a@t.com", "Alpha")
    await client.post(f"/matches/requests/{req['id']}/squad/confirm", headers=auth(token))

    me_reqs = (await client.get("/matches/requests/me", headers=auth(token))).json()
    locked = next(r for r in me_reqs if r["id"] == req["id"])
    assert locked["confirmed_squad_elo"] is not None
    assert locked["confirmed_squad_elo"] > 0


@pytest.mark.asyncio
async def test_withdraw_from_squad(client):
    token, team_id, req = await setup_team_with_request(client, "a@t.com", "Alpha")

    r = await client.post(
        f"/matches/requests/{req['id']}/squad/withdraw", headers=auth(token)
    )
    assert r.status_code == 200
    assert r.json()["status"] == "WITHDRAWN"


@pytest.mark.asyncio
async def test_withdraw_then_reconfirm(client):
    """After withdrawing a player can re-confirm (slot re-opens)."""
    token, team_id, req = await setup_team_with_request(client, "a@t.com", "Alpha")

    await client.post(f"/matches/requests/{req['id']}/squad/withdraw", headers=auth(token))
    r = await client.post(f"/matches/requests/{req['id']}/squad/confirm", headers=auth(token))
    assert r.status_code == 200
    assert r.json()["status"] == "CONFIRMED"


@pytest.mark.asyncio
async def test_non_squad_member_cannot_confirm(client):
    token_a, _, req = await setup_team_with_request(client, "a@t.com", "Alpha")
    token_b = await register_player(client, email="b@t.com", name="Bob", position="FWD")

    r = await client.post(
        f"/matches/requests/{req['id']}/squad/confirm", headers=auth(token_b)
    )
    assert r.status_code == 409


@pytest.mark.asyncio
async def test_any_team_member_can_create_request(client):
    """A non-captain team member should be able to create a match request."""
    token_cap = await register_player(client, email="cap@t.com", name="Captain")
    token_mem = await register_player(client, email="mem@t.com", name="Member", position="FWD")

    # Get member player id
    mem_id = (await client.get("/players/me", headers=auth(token_mem))).json()["id"]

    # Create team as captain, invite and accept member
    team = (await client.post("/teams/", json={"name": "Squad FC"}, headers=auth(token_cap))).json()
    team_id = team["id"]
    invite = (await client.post(
        f"/teams/{team_id}/invite", json={"player_id": mem_id}, headers=auth(token_cap)
    )).json()
    await client.post(f"/invites/{invite['id']}/accept", headers=auth(token_mem))

    # Member (not captain) creates request
    r = await client.post(
        "/matches/requests",
        json={**REQUEST_BASE, "team_id": team_id},
        headers=auth(token_mem),
    )
    assert r.status_code == 201
    assert r.json()["status"] == "AWAITING_SQUAD"
