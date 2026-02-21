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


@pytest.mark.asyncio
async def test_get_me(client):
    token = await register_player(client, position="GK")
    r = await client.get("/players/me", headers=auth(token))
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "Alice"
    assert data["position"] == "GK"
    assert data["elo_rating"] == 1000.0
    assert data["matches_played"] == 0
    assert data["is_banned"] is False


@pytest.mark.asyncio
async def test_update_me_name(client):
    token = await register_player(client)
    r = await client.put("/players/me", json={"name": "Alicia"}, headers=auth(token))
    assert r.status_code == 200
    assert r.json()["name"] == "Alicia"


@pytest.mark.asyncio
async def test_update_me_position(client):
    token = await register_player(client, position="MID")
    r = await client.put("/players/me", json={"position": "FWD"}, headers=auth(token))
    assert r.status_code == 200
    assert r.json()["position"] == "FWD"


@pytest.mark.asyncio
async def test_field_owner_cannot_access_player_route(client):
    from tests.conftest import register_field_owner
    token = await register_field_owner(client)
    r = await client.get("/players/me", headers=auth(token))
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_public_player_profile(client):
    token = await register_player(client, name="Visible")
    player_id = (await client.get("/players/me", headers=auth(token))).json()["id"]

    # Public endpoint — no auth
    r = await client.get(f"/players/{player_id}")
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "Visible"
    assert data["matches_played"] == 0
    # user_id should NOT be in public profile
    assert "user_id" not in data
    # ban details should NOT be in public profile
    assert "is_banned" not in data


@pytest.mark.asyncio
async def test_public_player_not_found(client):
    r = await client.get("/players/9999")
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_elo_history_empty(client):
    token = await register_player(client)
    player_id = (await client.get("/players/me", headers=auth(token))).json()["id"]

    r = await client.get(f"/players/{player_id}/elo")
    assert r.status_code == 200
    assert r.json() == []


@pytest.mark.asyncio
async def test_elo_history_after_match(client):
    """After recording a result, both players should have ELO history entries."""
    token_a = await register_player(client, email="a@t.com", name="Alpha")
    token_b = await register_player(client, email="b@t.com", name="Beta", position="FWD")

    player_a_id = (await client.get("/players/me", headers=auth(token_a))).json()["id"]
    player_b_id = (await client.get("/players/me", headers=auth(token_b))).json()["id"]

    team_a = (await client.post("/teams/", json={"name": "A"}, headers=auth(token_a))).json()
    team_b = (await client.post("/teams/", json={"name": "B"}, headers=auth(token_b))).json()

    req_a = (await client.post(
        "/matches/requests", json={**REQUEST_BASE, "team_id": team_a["id"]}, headers=auth(token_a)
    )).json()
    req_b = (await client.post(
        "/matches/requests", json={**REQUEST_BASE, "team_id": team_b["id"]}, headers=auth(token_b)
    )).json()

    await client.post(f"/matches/requests/{req_a['id']}/squad/confirm", headers=auth(token_a))
    await client.post(f"/matches/requests/{req_b['id']}/squad/confirm", headers=auth(token_b))

    match = (await client.post(
        f"/matches/requests/{req_a['id']}/match", headers=auth(token_a)
    )).json()

    await client.post(
        f"/matches/{match['id']}/result",
        json={"score_a": 2, "score_b": 1},
        headers=auth(token_a),
    )

    hist_a = (await client.get(f"/players/{player_a_id}/elo")).json()
    hist_b = (await client.get(f"/players/{player_b_id}/elo")).json()

    assert len(hist_a) == 1
    assert len(hist_b) == 1
    # Winner's delta is positive
    assert hist_a[0]["delta"] > 0
    # Loser's delta is negative
    assert hist_b[0]["delta"] < 0
