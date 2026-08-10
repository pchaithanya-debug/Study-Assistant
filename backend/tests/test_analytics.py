from conftest import onboarding

SAMPLE = b"Kinematics is the branch of physics describing motion. "
SAMPLE += b"Velocity is the rate of change of displacement. "
SAMPLE += b"Acceleration is the rate of change of velocity. "
SAMPLE += b"Newton's second law states force equals mass times acceleration. "


def test_analytics_and_dashboard(client, user_a):
    onboarding(client, user_a, "User A", subjects=[{"name": "Physics", "skill_level": "Beginner"}])
    up = client.post(
        "/api/documents/upload", headers=user_a,
        files={"file": ("physics.txt", SAMPLE, "text/plain")},
    ).json()

    # record a study session
    sessions = client.post("/api/timer/sessions", headers=user_a, json={
        "subject_name": "Physics", "topic": "Kinematics", "mode": "pomodoro", "duration_minutes": 25,
    })
    assert sessions.status_code == 201

    # dashboard reflects real data
    dash = client.get("/api/dashboard", headers=user_a).json()
    assert dash["total_study_minutes"] >= 25
    assert dash["streak"] >= 1

    # quiz once, then analytics shows the attempt
    quiz = client.post("/api/quizzes/generate", headers=user_a, json={
        "document_id": up["id"], "question_count": 3,
    }).json()
    answers = [{"question_id": q["id"], "answer": q["options"][0]} for q in quiz["questions"]]
    client.post(f"/api/quizzes/{quiz['id']}/submit", headers=user_a,
                json={"answers": answers, "time_taken_seconds": 5})

    prog = client.get("/api/progress", headers=user_a).json()
    assert prog["quizzes_taken"] == 1
    assert prog["total_study_minutes"] >= 25
    assert prog["quiz_scores_over_time"]
    assert prog["topic_performance"]
