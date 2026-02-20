import pytest
from tests.conftest import auth, register_player


@pytest.mark.asyncio
async def test_get_me(client):
    token = await register_player(client, position="GK")
    r = await client.get("/players/me", headers=auth(token))
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "Alice"
    assert data["position"] == "GK"
    assert data["elo_rating"] == 1000.0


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
