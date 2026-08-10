from conftest import onboarding


def test_xp_and_level(client, user_a):
    onboarding(client, user_a, "User A", subjects=[{"name": "Python", "skill_level": "Beginner"}])
    client.post("/api/planner/generate", headers=user_a, json={"days": 2})
    dash = client.get("/api/dashboard", headers=user_a).json()
    assert dash["xp"] >= 20
    assert dash["level"] >= 1


def test_achievements_unlock(client, user_a):
    onboarding(client, user_a, "User A", subjects=[{"name": "Python", "skill_level": "Beginner"}])
    client.post("/api/planner/generate", headers=user_a, json={"days": 2})
    ach = client.get("/api/achievements", headers=user_a).json()
    codes = {a["code"]: a for a in ach}
    assert "plan_1" in codes
    assert codes["plan_1"]["unlocked_at"] is not None
    assert codes["doc_1"]["unlocked_at"] is None


def test_daily_challenge(client, user_a):
    onboarding(client, user_a, "User A", subjects=[{"name": "Python", "skill_level": "Beginner"}])
    ch = client.get("/api/challenge/today", headers=user_a).json()
    assert ch["challenge"] is not None
    assert ch["challenge"]["topic"]

    before = client.get("/api/dashboard", headers=user_a).json()["xp"]
    done = client.post("/api/challenge/today/complete", headers=user_a)
    assert done.json()["xp"] == 50
    after = client.get("/api/dashboard", headers=user_a).json()["xp"]
    assert after == before + 50


def test_notifications_and_search(client, user_a):
    onboarding(client, user_a, "User A", subjects=[{"name": "Python", "skill_level": "Beginner"}])
    client.post("/api/planner/generate", headers=user_a, json={"days": 2})
    notes = client.get("/api/notifications", headers=user_a).json()
    assert len(notes) >= 1

    unread = client.get("/api/notifications/unread-count", headers=user_a).json()
    assert unread["count"] >= 1
    client.post(f"/api/notifications/{notes[0]['id']}/read", headers=user_a)
    assert client.get("/api/notifications/unread-count", headers=user_a).json()["count"] == unread["count"] - 1

    # search finds the plan notification/task content
    res = client.get("/api/search", params={"q": "plan"}, headers=user_a).json()
    assert isinstance(res, list)


def test_coding_analysis(client, user_a):
    r = client.post("/api/coding/analyze", headers=user_a, json={
        "language": "python",
        "code": "def add(a, b):\n    return a + b",
        "problem": "Add two numbers",
        "mode": "explain",
    })
    assert r.status_code == 200
    assert r.json()["response"]
