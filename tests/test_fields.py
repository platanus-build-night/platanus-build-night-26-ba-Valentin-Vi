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
    assert data["min_elo"] is None
    assert data["available_formats"] is None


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
    r = await client.get("/fields/", params={"lat": 51.556, "lng": -0.279, "radius_km": 1})
    assert r.status_code == 200
    assert len(r.json()) == 1


@pytest.mark.asyncio
async def test_browse_fields_geo_filter_miss(client):
    token = await register_field_owner(client)
    await client.post("/fields/", json=FIELD_PAYLOAD, headers=auth(token))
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


@pytest.mark.asyncio
async def test_create_field_with_restrictions(client):
    token = await register_field_owner(client)
    payload = {
        **FIELD_PAYLOAD,
        "min_age": 18,
        "max_age": 40,
        "min_elo": 900.0,
        "max_elo": 1200.0,
        "price_per_match": 50.0,
        "available_formats": ["5v5", "7v7"],
    }
    r = await client.post("/fields/", json=payload, headers=auth(token))
    assert r.status_code == 201
    data = r.json()
    assert data["min_age"] == 18
    assert data["max_age"] == 40
    assert data["min_elo"] == 900.0
    assert data["max_elo"] == 1200.0
    assert data["price_per_match"] == 50.0
    assert data["available_formats"] == ["5v5", "7v7"]


@pytest.mark.asyncio
async def test_update_field_available_formats(client):
    token = await register_field_owner(client)
    created = (await client.post("/fields/", json=FIELD_PAYLOAD, headers=auth(token))).json()

    r = await client.put(
        f"/fields/{created['id']}",
        json={"available_formats": ["5v5", "11v11"]},
        headers=auth(token),
    )
    assert r.status_code == 200
    assert r.json()["available_formats"] == ["5v5", "11v11"]


@pytest.mark.asyncio
async def test_available_formats_round_trip(client):
    """available_formats stored as JSON text, deserialized back to list."""
    token = await register_field_owner(client)
    payload = {**FIELD_PAYLOAD, "available_formats": ["7v7"]}
    created_id = (await client.post("/fields/", json=payload, headers=auth(token))).json()["id"]

    fetched = (await client.get(f"/fields/{created_id}")).json()
    assert isinstance(fetched["available_formats"], list)
    assert fetched["available_formats"] == ["7v7"]
