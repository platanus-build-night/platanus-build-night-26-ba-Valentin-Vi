import pytest
from tests.conftest import auth, register_player


@pytest.mark.asyncio
async def test_create_team(client):
    token = await register_player(client)
    r = await client.post("/teams/", json={"name": "FC Test"}, headers=auth(token))
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "FC Test"
    assert len(data["players"]) == 1  # captain auto-added


@pytest.mark.asyncio
async def test_get_team(client):
    token = await register_player(client)
    created = (await client.post("/teams/", json={"name": "Team A"}, headers=auth(token))).json()
    r = await client.get(f"/teams/{created['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == created["id"]


@pytest.mark.asyncio
async def test_get_team_not_found(client):
    r = await client.get("/teams/9999")
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_invite_flow(client):
    token_a = await register_player(client, email="captain@test.com", name="Captain")
    token_b = await register_player(client, email="invitee@test.com", name="Rookie", position="FWD")

    # Get invitee player id
    me_b = (await client.get("/players/me", headers=auth(token_b))).json()
    player_b_id = me_b["id"]

    # Create team as captain
    team = (await client.post("/teams/", json={"name": "Dream Team"}, headers=auth(token_a))).json()
    team_id = team["id"]

    # Send invite
    r = await client.post(f"/teams/{team_id}/invite",
                          json={"player_id": player_b_id}, headers=auth(token_a))
    assert r.status_code == 201
    invite = r.json()
    assert invite["status"] == "PENDING"
    invite_id = invite["id"]

    # List pending invites for invitee
    r = await client.get("/players/me/invites", headers=auth(token_b))
    assert r.status_code == 200
    assert any(i["id"] == invite_id for i in r.json())

    # Accept
    r = await client.post(f"/invites/{invite_id}/accept", headers=auth(token_b))
    assert r.status_code == 200
    assert r.json()["status"] == "ACCEPTED"

    # Team should now have 2 players
    r = await client.get(f"/teams/{team_id}")
    assert len(r.json()["players"]) == 2


@pytest.mark.asyncio
async def test_decline_invite(client):
    token_a = await register_player(client, email="cap@test.com", name="Cap")
    token_b = await register_player(client, email="inv@test.com", name="Inv", position="DEF")

    me_b = (await client.get("/players/me", headers=auth(token_b))).json()
    team = (await client.post("/teams/", json={"name": "T"}, headers=auth(token_a))).json()

    invite = (await client.post(f"/teams/{team['id']}/invite",
                                json={"player_id": me_b["id"]}, headers=auth(token_a))).json()

    r = await client.post(f"/invites/{invite['id']}/decline", headers=auth(token_b))
    assert r.status_code == 200
    assert r.json()["status"] == "DECLINED"


@pytest.mark.asyncio
async def test_non_captain_cannot_invite(client):
    token_a = await register_player(client, email="cap2@test.com", name="Cap2")
    token_b = await register_player(client, email="rando@test.com", name="Rando", position="GK")

    me_b = (await client.get("/players/me", headers=auth(token_b))).json()
    team = (await client.post("/teams/", json={"name": "T2"}, headers=auth(token_a))).json()

    # token_b tries to invite (not captain)
    r = await client.post(f"/teams/{team['id']}/invite",
                          json={"player_id": me_b["id"]}, headers=auth(token_b))
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_duplicate_invite_rejected(client):
    token_a = await register_player(client, email="dup_cap@test.com", name="DupCap")
    token_b = await register_player(client, email="dup_inv@test.com", name="DupInv", position="FWD")

    me_b = (await client.get("/players/me", headers=auth(token_b))).json()
    team = (await client.post("/teams/", json={"name": "T3"}, headers=auth(token_a))).json()

    await client.post(f"/teams/{team['id']}/invite",
                      json={"player_id": me_b["id"]}, headers=auth(token_a))
    r = await client.post(f"/teams/{team['id']}/invite",
                          json={"player_id": me_b["id"]}, headers=auth(token_a))
    assert r.status_code == 409
