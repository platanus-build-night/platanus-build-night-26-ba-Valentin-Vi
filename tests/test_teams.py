import pytest
from tests.conftest import auth, register_player


@pytest.mark.asyncio
async def test_create_team(client):
    token = await register_player(client)
    r = await client.post("/teams/", json={"name": "FC Test"}, headers=auth(token))
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "FC Test"
    assert data["is_open"] is True
    assert len(data["players"]) == 1  # captain auto-added


@pytest.mark.asyncio
async def test_create_team_closed(client):
    token = await register_player(client)
    r = await client.post("/teams/", json={"name": "Closed FC", "is_open": False}, headers=auth(token))
    assert r.status_code == 201
    assert r.json()["is_open"] is False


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

    me_b = (await client.get("/players/me", headers=auth(token_b))).json()
    player_b_id = me_b["id"]

    team = (await client.post("/teams/", json={"name": "Dream Team"}, headers=auth(token_a))).json()
    team_id = team["id"]

    r = await client.post(f"/teams/{team_id}/invite",
                          json={"player_id": player_b_id}, headers=auth(token_a))
    assert r.status_code == 201
    invite = r.json()
    assert invite["status"] == "PENDING"
    invite_id = invite["id"]

    r = await client.get("/players/me/invites", headers=auth(token_b))
    assert r.status_code == 200
    assert any(i["id"] == invite_id for i in r.json())

    r = await client.post(f"/invites/{invite_id}/accept", headers=auth(token_b))
    assert r.status_code == 200
    assert r.json()["status"] == "ACCEPTED"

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


@pytest.mark.asyncio
async def test_list_teams(client):
    token = await register_player(client)
    await client.post("/teams/", json={"name": "FindMe"}, headers=auth(token))
    r = await client.get("/teams/")
    assert r.status_code == 200
    assert len(r.json()) >= 1


@pytest.mark.asyncio
async def test_list_teams_name_filter(client):
    token = await register_player(client)
    await client.post("/teams/", json={"name": "Unique Dragons FC"}, headers=auth(token))
    r = await client.get("/teams/", params={"name": "dragons"})
    assert r.status_code == 200
    assert any("Dragons" in t["name"] for t in r.json())


@pytest.mark.asyncio
async def test_leaderboard(client):
    token_a = await register_player(client, email="a@t.com", name="Alpha")
    token_b = await register_player(client, email="b@t.com", name="Beta", position="FWD")
    await client.post("/teams/", json={"name": "Team Alpha"}, headers=auth(token_a))
    await client.post("/teams/", json={"name": "Team Beta"}, headers=auth(token_b))

    r = await client.get("/teams/leaderboard")
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 2
    # Should be sorted by avg_elo descending
    elos = [t["avg_elo"] for t in data]
    assert elos == sorted(elos, reverse=True)


@pytest.mark.asyncio
async def test_join_request_flow(client):
    token_cap = await register_player(client, email="cap@t.com", name="Captain")
    token_app = await register_player(client, email="app@t.com", name="Applicant", position="DEF")

    team = (await client.post("/teams/", json={"name": "Open FC"}, headers=auth(token_cap))).json()
    team_id = team["id"]

    # Applicant submits join request
    r = await client.post(f"/teams/{team_id}/join", headers=auth(token_app))
    assert r.status_code == 201
    jr = r.json()
    assert jr["status"] == "PENDING"
    jr_id = jr["id"]

    # Captain views join requests
    r = await client.get(f"/teams/{team_id}/join-requests", headers=auth(token_cap))
    assert r.status_code == 200
    assert any(j["id"] == jr_id for j in r.json())

    # Captain accepts
    r = await client.post(f"/join-requests/{jr_id}/accept", headers=auth(token_cap))
    assert r.status_code == 200
    assert r.json()["status"] == "ACCEPTED"

    # Player should now be in the team
    team_data = (await client.get(f"/teams/{team_id}")).json()
    player_ids = [p["id"] for p in team_data["players"]]
    app_id = (await client.get("/players/me", headers=auth(token_app))).json()["id"]
    assert app_id in player_ids


@pytest.mark.asyncio
async def test_join_closed_team_rejected(client):
    token_cap = await register_player(client, email="cap@t.com", name="Captain")
    token_app = await register_player(client, email="app@t.com", name="Applicant", position="DEF")

    team = (await client.post(
        "/teams/", json={"name": "Closed FC", "is_open": False}, headers=auth(token_cap)
    )).json()

    r = await client.post(f"/teams/{team['id']}/join", headers=auth(token_app))
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_decline_join_request(client):
    token_cap = await register_player(client, email="cap@t.com", name="Captain")
    token_app = await register_player(client, email="app@t.com", name="Applicant", position="DEF")

    team = (await client.post("/teams/", json={"name": "FC"}, headers=auth(token_cap))).json()
    jr = (await client.post(f"/teams/{team['id']}/join", headers=auth(token_app))).json()

    r = await client.post(f"/join-requests/{jr['id']}/decline", headers=auth(token_cap))
    assert r.status_code == 200
    assert r.json()["status"] == "DECLINED"


@pytest.mark.asyncio
async def test_duplicate_join_request_rejected(client):
    token_cap = await register_player(client, email="cap@t.com", name="Captain")
    token_app = await register_player(client, email="app@t.com", name="Applicant", position="DEF")

    team = (await client.post("/teams/", json={"name": "FC"}, headers=auth(token_cap))).json()
    await client.post(f"/teams/{team['id']}/join", headers=auth(token_app))
    r = await client.post(f"/teams/{team['id']}/join", headers=auth(token_app))
    assert r.status_code == 409
