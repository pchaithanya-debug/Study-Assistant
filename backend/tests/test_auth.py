def test_register(client):
    r = client.post("/api/auth/register", json={
        "email": "newuser@test.com", "password": "secret123", "full_name": "New User",
    })
    assert r.status_code == 201
    assert "access_token" in r.json()
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "newuser@test.com"


def test_duplicate_register(client):
    r = client.post("/api/auth/register", json={"email": "dup@test.com", "password": "secret123"})
    assert r.status_code == 201
    r2 = client.post("/api/auth/register", json={"email": "dup@test.com", "password": "secret123"})
    assert r2.status_code == 400


def test_login_success(client):
    client.post("/api/auth/register", json={"email": "login@test.com", "password": "secret123"})
    r = client.post("/api/auth/login", json={"email": "login@test.com", "password": "secret123"})
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_login_invalid_password(client):
    client.post("/api/auth/register", json={"email": "bad@test.com", "password": "secret123"})
    r = client.post("/api/auth/login", json={"email": "bad@test.com", "password": "wrongpass"})
    assert r.status_code == 401


def test_login_nonexistent(client):
    r = client.post("/api/auth/login", json={"email": "nobody@test.com", "password": "x"})
    assert r.status_code == 401


def test_me_requires_auth(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401
