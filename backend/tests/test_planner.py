from conftest import onboarding


def test_plan_generation_and_task_completion(client, user_a):
    onboarding(client, user_a, "User A", subjects=[
        {"name": "Python", "skill_level": "Intermediate", "topics": [{"name": "Recursion"}]},
        {"name": "DBMS", "skill_level": "Beginner", "topics": [{"name": "Normalization"}]},
    ])
    r = client.post("/api/planner/generate", headers=user_a, json={"days": 4, "daily_minutes": 60})
    assert r.status_code == 201, r.text
    plan = r.json()
    assert len(plan["tasks"]) >= 4

    task = plan["tasks"][0]
    patch = client.patch(f"/api/planner/tasks/{task['id']}", headers=user_a, json={"status": "completed"})
    assert patch.status_code == 200
    assert patch.json()["status"] == "completed"

    # completing a task awards XP
    dash = client.get("/api/dashboard", headers=user_a).json()
    assert dash["xp"] >= 20

    # reschedule
    patch2 = client.patch(f"/api/planner/tasks/{task['id']}", headers=user_a, json={"date": "2026-12-01"})
    assert patch2.json()["status"] == "rescheduled"


def test_user_cannot_patch_other_users_task(client, user_a, user_b):
    onboarding(client, user_a, "User A", subjects=[{"name": "Python", "skill_level": "Beginner"}])
    onboarding(client, user_b, "User B", subjects=[{"name": "Maths", "skill_level": "Beginner"}])
    plan_b = client.post("/api/planner/generate", headers=user_b, json={"days": 2}).json()
    task_b = plan_b["tasks"][0]
    r = client.patch(f"/api/planner/tasks/{task_b['id']}", headers=user_a, json={"status": "completed"})
    assert r.status_code == 404
