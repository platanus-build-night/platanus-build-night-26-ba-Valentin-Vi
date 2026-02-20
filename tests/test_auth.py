import pytest
from tests.conftest import auth, register_player


@pytest.mark.asyncio
async def test_register_player(client):
    r = await client.post("/auth/register", json={
        "email": "a@test.com", "password": "pw",
        "user_type": "PLAYER", "name": "Alice", "position": "MID",
    })
    assert r.status_code == 201
    assert "access_token" in r.json()


@pytest.mark.asyncio
async def test_register_field_owner(client):
    r = await client.post("/auth/register", json={
        "email": "owner@test.com", "password": "pw",
        "user_type": "FIELD_OWNER", "name": "Bob",
    })
    assert r.status_code == 201


@pytest.mark.asyncio
async def test_register_player_missing_position(client):
    r = await client.post("/auth/register", json={
        "email": "a@test.com", "password": "pw",
        "user_type": "PLAYER", "name": "Alice",
    })
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_register_duplicate_email(client):
    payload = {"email": "dup@test.com", "password": "pw",
               "user_type": "PLAYER", "name": "X", "position": "GK"}
    await client.post("/auth/register", json=payload)
    r = await client.post("/auth/register", json=payload)
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_login_success(client):
    await register_player(client)
    r = await client.post("/auth/login", json={"email": "player@test.com", "password": "secret"})
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    await register_player(client)
    r = await client.post("/auth/login", json={"email": "player@test.com", "password": "wrong"})
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_protected_route_no_token(client):
    r = await client.get("/players/me")
    assert r.status_code == 401
