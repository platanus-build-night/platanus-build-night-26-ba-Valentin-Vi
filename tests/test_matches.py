import pytest
from tests.conftest import auth, register_player

BASE_LAT, BASE_LNG = 51.5, -0.1


async def setup_team(client, email, name, position="MID"):
    token = await register_player(client, email=email, name=name, position=position)
    team_r = await client.post("/teams/", json={"name": f"{name}'s Team"}, headers=auth(token))
    team_id = team_r.json()["id"]
    return token, team_id


REQUEST_BASE = {
    "format": "5v5",
    "preferred_date": "2026-06-01",
    "time_start": "10:00:00",
    "time_end": "12:00:00",
    "search_lat": BASE_LAT,
    "search_lng": BASE_LNG,
    "search_radius_km": 20,
}


@pytest.mark.asyncio
async def test_create_match_request(client):
    token, team_id = await setup_team(client, "a@t.com", "Alpha")
    payload = {**REQUEST_BASE, "team_id": team_id}
    r = await client.post("/matches/requests", json=payload, headers=auth(token))
    assert r.status_code == 201
    assert r.json()["status"] == "OPEN"


@pytest.mark.asyncio
async def test_my_requests(client):
    token, team_id = await setup_team(client, "a@t.com", "Alpha")
    await client.post("/matches/requests", json={**REQUEST_BASE, "team_id": team_id}, headers=auth(token))
    r = await client.get("/matches/requests/me", headers=auth(token))
    assert r.status_code == 200
    assert len(r.json()) == 1


@pytest.mark.asyncio
async def test_cancel_request(client):
    token, team_id = await setup_team(client, "a@t.com", "Alpha")
    req = (await client.post("/matches/requests", json={**REQUEST_BASE, "team_id": team_id},
                             headers=auth(token))).json()
    r = await client.delete(f"/matches/requests/{req['id']}", headers=auth(token))
    assert r.status_code == 204

    # Should no longer appear in open requests
    open_reqs = (await client.get("/matches/requests/me", headers=auth(token))).json()
    assert not any(req2["id"] == req["id"] for req2 in open_reqs)


@pytest.mark.asyncio
async def test_matchmaking_success(client):
    token_a, team_a = await setup_team(client, "a@t.com", "Alpha")
    token_b, team_b = await setup_team(client, "b@t.com", "Beta", position="FWD")

    req_a = (await client.post("/matches/requests",
                               json={**REQUEST_BASE, "team_id": team_a},
                               headers=auth(token_a))).json()

    await client.post("/matches/requests",
                      json={**REQUEST_BASE, "team_id": team_b},
                      headers=auth(token_b))

    # Trigger matchmaking from team A's perspective
    r = await client.post(f"/matches/requests/{req_a['id']}/match", headers=auth(token_a))
    assert r.status_code == 200
    match = r.json()
    assert match["status"] == "SCHEDULED"
    assert {match["team_a_id"], match["team_b_id"]} == {team_a, team_b}


@pytest.mark.asyncio
async def test_matchmaking_no_opponent(client):
    token_a, team_a = await setup_team(client, "a@t.com", "Alpha")
    req_a = (await client.post("/matches/requests",
                               json={**REQUEST_BASE, "team_id": team_a},
                               headers=auth(token_a))).json()
    r = await client.post(f"/matches/requests/{req_a['id']}/match", headers=auth(token_a))
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_matchmaking_no_overlap_time(client):
    token_a, team_a = await setup_team(client, "a@t.com", "Alpha")
    token_b, team_b = await setup_team(client, "b@t.com", "Beta")

    await client.post("/matches/requests",
                      json={**REQUEST_BASE, "time_start": "08:00:00", "time_end": "09:00:00",
                            "team_id": team_a},
                      headers=auth(token_a))

    req_b = (await client.post("/matches/requests",
                               json={**REQUEST_BASE, "time_start": "10:00:00", "time_end": "12:00:00",
                                     "team_id": team_b},
                               headers=auth(token_b))).json()

    r = await client.post(f"/matches/requests/{req_b['id']}/match", headers=auth(token_b))
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_my_matches(client):
    token_a, team_a = await setup_team(client, "a@t.com", "Alpha")
    token_b, team_b = await setup_team(client, "b@t.com", "Beta")

    req_a = (await client.post("/matches/requests",
                               json={**REQUEST_BASE, "team_id": team_a},
                               headers=auth(token_a))).json()
    await client.post("/matches/requests",
                      json={**REQUEST_BASE, "team_id": team_b},
                      headers=auth(token_b))
    await client.post(f"/matches/requests/{req_a['id']}/match", headers=auth(token_a))

    r = await client.get("/matches/", headers=auth(token_a))
    assert r.status_code == 200
    assert len(r.json()) == 1
