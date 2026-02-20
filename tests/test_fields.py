import pytest
from tests.conftest import auth, register_field_owner, register_player

FIELD_PAYLOAD = {
    "name": "Wembley",
    "description": "Historic ground",
    "address": "London, UK",
    "latitude": 51.5560,
    "longitude": -0.2796,
}


@pytest.mark.asyncio
async def test_create_field(client):
    token = await register_field_owner(client)
    r = await client.post("/fields/", json=FIELD_PAYLOAD, headers=auth(token))
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "Wembley"
    assert data["is_active"] is True


@pytest.mark.asyncio
async def test_player_cannot_create_field(client):
    token = await register_player(client)
    r = await client.post("/fields/", json=FIELD_PAYLOAD, headers=auth(token))
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_get_field(client):
    token = await register_field_owner(client)
    created = (await client.post("/fields/", json=FIELD_PAYLOAD, headers=auth(token))).json()
    r = await client.get(f"/fields/{created['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == created["id"]


@pytest.mark.asyncio
async def test_browse_fields_no_filter(client):
    token = await register_field_owner(client)
    await client.post("/fields/", json=FIELD_PAYLOAD, headers=auth(token))
    r = await client.get("/fields/")
    assert r.status_code == 200
    assert len(r.json()) >= 1


@pytest.mark.asyncio
async def test_browse_fields_geo_filter_hits(client):
    token = await register_field_owner(client)
    await client.post("/fields/", json=FIELD_PAYLOAD, headers=auth(token))
    # Search from very close to Wembley
    r = await client.get("/fields/", params={"lat": 51.556, "lng": -0.279, "radius_km": 1})
    assert r.status_code == 200
    assert len(r.json()) == 1


@pytest.mark.asyncio
async def test_browse_fields_geo_filter_miss(client):
    token = await register_field_owner(client)
    await client.post("/fields/", json=FIELD_PAYLOAD, headers=auth(token))
    # Search from Rome — should find nothing
    r = await client.get("/fields/", params={"lat": 41.9, "lng": 12.5, "radius_km": 10})
    assert r.status_code == 200
    assert len(r.json()) == 0


@pytest.mark.asyncio
async def test_update_field(client):
    token = await register_field_owner(client)
    created = (await client.post("/fields/", json=FIELD_PAYLOAD, headers=auth(token))).json()
    r = await client.put(f"/fields/{created['id']}", json={"name": "New Wembley"}, headers=auth(token))
    assert r.status_code == 200
    assert r.json()["name"] == "New Wembley"


@pytest.mark.asyncio
async def test_update_field_wrong_owner(client):
    token_a = await register_field_owner(client, email="owner_a@test.com", name="OwnerA")
    token_b = await register_field_owner(client, email="owner_b@test.com", name="OwnerB")
    created = (await client.post("/fields/", json=FIELD_PAYLOAD, headers=auth(token_a))).json()
    r = await client.put(f"/fields/{created['id']}", json={"name": "Hacked"}, headers=auth(token_b))
    assert r.status_code == 403
