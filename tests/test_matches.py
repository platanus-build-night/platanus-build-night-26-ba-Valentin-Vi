import pytest
from tests.conftest import auth, register_player

BASE_LAT, BASE_LNG = 51.5, -0.1


async def setup_team(client, email, name, position="MID"):
    token = await register_player(client, email=email, name=name, position=position)
    team_r = await client.post("/teams/", json={"name": f"{name}'s Team"}, headers=auth(token))
    team_id = team_r.json()["id"]
    return token, team_id


async def create_open_request(client, token, team_id, **overrides):
    """
    Create a match request and immediately confirm the single-player squad so
    the request transitions to OPEN (ready for matchmaking).
    """
    payload = {
        "format": "5v5",
        "preferred_date": "2026-06-01",
        "time_start": "10:00:00",
        "time_end": "12:00:00",
        "search_lat": BASE_LAT,
        "search_lng": BASE_LNG,
        "search_radius_km": 20,
        "team_id": team_id,
        **overrides,
    }
    req = (await client.post("/matches/requests", json=payload, headers=auth(token))).json()
    # Confirm the single-player squad so status → OPEN
    await client.post(f"/matches/requests/{req['id']}/squad/confirm", headers=auth(token))
    return req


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
    # New requests start as AWAITING_SQUAD
    assert r.json()["status"] == "AWAITING_SQUAD"


@pytest.mark.asyncio
async def test_my_requests_shows_awaiting_and_open(client):
    token, team_id = await setup_team(client, "a@t.com", "Alpha")
    req_raw = (await client.post(
        "/matches/requests", json={**REQUEST_BASE, "team_id": team_id}, headers=auth(token)
    )).json()
    # Before confirmation → AWAITING_SQUAD, still visible
    r = await client.get("/matches/requests/me", headers=auth(token))
    assert r.status_code == 200
    assert len(r.json()) == 1

    # After confirmation → OPEN, still visible
    await client.post(f"/matches/requests/{req_raw['id']}/squad/confirm", headers=auth(token))
    r2 = await client.get("/matches/requests/me", headers=auth(token))
    assert r2.status_code == 200
    assert len(r2.json()) == 1


@pytest.mark.asyncio
async def test_cancel_request_awaiting_squad(client):
    token, team_id = await setup_team(client, "a@t.com", "Alpha")
    req = (await client.post(
        "/matches/requests", json={**REQUEST_BASE, "team_id": team_id}, headers=auth(token)
    )).json()
    r = await client.delete(f"/matches/requests/{req['id']}", headers=auth(token))
    assert r.status_code == 204

    open_reqs = (await client.get("/matches/requests/me", headers=auth(token))).json()
    assert not any(rq["id"] == req["id"] for rq in open_reqs)


@pytest.mark.asyncio
async def test_cancel_request_open(client):
    token, team_id = await setup_team(client, "a@t.com", "Alpha")
    req = await create_open_request(client, token, team_id)
    r = await client.delete(f"/matches/requests/{req['id']}", headers=auth(token))
    assert r.status_code == 204


@pytest.mark.asyncio
async def test_matchmaking_success(client):
    token_a, team_a = await setup_team(client, "a@t.com", "Alpha")
    token_b, team_b = await setup_team(client, "b@t.com", "Beta", position="FWD")

    req_a = await create_open_request(client, token_a, team_a)
    await create_open_request(client, token_b, team_b)

    r = await client.post(f"/matches/requests/{req_a['id']}/match", headers=auth(token_a))
    assert r.status_code == 200
    match = r.json()
    assert match["status"] == "PROPOSED"
    assert {match["team_a_id"], match["team_b_id"]} == {team_a, team_b}


@pytest.mark.asyncio
async def test_matchmaking_no_opponent(client):
    token_a, team_a = await setup_team(client, "a@t.com", "Alpha")
    req_a = await create_open_request(client, token_a, team_a)
    r = await client.post(f"/matches/requests/{req_a['id']}/match", headers=auth(token_a))
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_matchmaking_requires_open_status(client):
    """Matchmaking trigger should 409 if request is still AWAITING_SQUAD."""
    token_a, team_a = await setup_team(client, "a@t.com", "Alpha")
    req_a = (await client.post(
        "/matches/requests", json={**REQUEST_BASE, "team_id": team_a}, headers=auth(token_a)
    )).json()
    # Do NOT confirm — request stays AWAITING_SQUAD
    r = await client.post(f"/matches/requests/{req_a['id']}/match", headers=auth(token_a))
    assert r.status_code == 409


@pytest.mark.asyncio
async def test_matchmaking_no_overlap_time(client):
    token_a, team_a = await setup_team(client, "a@t.com", "Alpha")
    token_b, team_b = await setup_team(client, "b@t.com", "Beta")

    await create_open_request(
        client, token_a, team_a,
        time_start="08:00:00", time_end="09:00:00",
    )
    req_b = await create_open_request(
        client, token_b, team_b,
        time_start="10:00:00", time_end="12:00:00",
    )
    r = await client.post(f"/matches/requests/{req_b['id']}/match", headers=auth(token_b))
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_my_matches(client):
    token_a, team_a = await setup_team(client, "a@t.com", "Alpha")
    token_b, team_b = await setup_team(client, "b@t.com", "Beta")

    req_a = await create_open_request(client, token_a, team_a)
    await create_open_request(client, token_b, team_b)
    await client.post(f"/matches/requests/{req_a['id']}/match", headers=auth(token_a))

    r = await client.get("/matches/", headers=auth(token_a))
    assert r.status_code == 200
    assert len(r.json()) == 1


@pytest.mark.asyncio
async def test_record_result(client):
    token_a, team_a = await setup_team(client, "a@t.com", "Alpha")
    token_b, team_b = await setup_team(client, "b@t.com", "Beta", position="FWD")

    req_a = await create_open_request(client, token_a, team_a)
    await create_open_request(client, token_b, team_b)
    match = (await client.post(
        f"/matches/requests/{req_a['id']}/match", headers=auth(token_a)
    )).json()

    r = await client.post(
        f"/matches/{match['id']}/result",
        json={"score_a": 3, "score_b": 1},
        headers=auth(token_a),
    )
    assert r.status_code == 200
    data = r.json()
    assert data["score_a"] == 3
    assert data["score_b"] == 1
    assert data["status"] == "PLAYED"
    assert data["elo_applied"] is True


@pytest.mark.asyncio
async def test_result_idempotent(client):
    """Submitting result twice must not double-apply ELO."""
    token_a, team_a = await setup_team(client, "a@t.com", "Alpha")
    token_b, team_b = await setup_team(client, "b@t.com", "Beta", position="FWD")

    req_a = await create_open_request(client, token_a, team_a)
    await create_open_request(client, token_b, team_b)
    match = (await client.post(
        f"/matches/requests/{req_a['id']}/match", headers=auth(token_a)
    )).json()

    await client.post(
        f"/matches/{match['id']}/result",
        json={"score_a": 2, "score_b": 0},
        headers=auth(token_a),
    )
    elo_after_first = (await client.get("/players/me", headers=auth(token_a))).json()["elo_rating"]

    # Submit again — should be idempotent
    await client.post(
        f"/matches/{match['id']}/result",
        json={"score_a": 2, "score_b": 0},
        headers=auth(token_a),
    )
    elo_after_second = (await client.get("/players/me", headers=auth(token_a))).json()["elo_rating"]

    assert elo_after_first == pytest.approx(elo_after_second)


@pytest.mark.asyncio
async def test_non_captain_cannot_submit_result(client):
    token_a, team_a = await setup_team(client, "a@t.com", "Alpha")
    token_b, team_b = await setup_team(client, "b@t.com", "Beta", position="FWD")
    token_c = await register_player(client, email="c@t.com", name="Charlie", position="DEF")

    req_a = await create_open_request(client, token_a, team_a)
    await create_open_request(client, token_b, team_b)
    match = (await client.post(
        f"/matches/requests/{req_a['id']}/match", headers=auth(token_a)
    )).json()

    r = await client.post(
        f"/matches/{match['id']}/result",
        json={"score_a": 1, "score_b": 1},
        headers=auth(token_c),
    )
    assert r.status_code == 403
