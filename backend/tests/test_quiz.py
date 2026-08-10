from conftest import onboarding

SAMPLE = b"Normalization is the process of organizing data in a database. "
SAMPLE += b"The first normal form ensures each column contains atomic values. "
SAMPLE += b"The second normal form removes partial dependencies. "
SAMPLE += b"The third normal form removes transitive dependencies. "
SAMPLE += b"Boyce-Codd normal form is a stricter version of the third normal form. "
SAMPLE += b"Functional dependency means one attribute determines another attribute. "
SAMPLE += b"Database normalization reduces data redundancy. "


def _upload_doc(client, user_a, name="dbms.txt"):
    return client.post(
        "/api/documents/upload", headers=user_a,
        files={"file": (name, SAMPLE, "text/plain")},
    ).json()


def test_quiz_generation_and_scoring(client, user_a):
    up = _upload_doc(client, user_a)
    r = client.post("/api/quizzes/generate", headers=user_a, json={
        "document_id": up["id"],
        "question_count": 4,
        "question_type": "MCQ",
        "difficulty": "Medium",
    })
    assert r.status_code == 201, r.text
    quiz = r.json()
    assert len(quiz["questions"]) == 4
    assert quiz["questions"][0]["options"]
    qid = quiz["questions"][0]["id"]
    correct = quiz["questions"][0]["options"][0]

    submit = client.post(f"/api/quizzes/{quiz['id']}/submit", headers=user_a, json={
        "answers": [{"question_id": qid, "answer": correct}],
        "time_taken_seconds": 30,
    })
    assert submit.status_code == 200, submit.text
    attempt = submit.json()
    assert attempt["correct"] == 1
    assert attempt["percentage"] == 25.0

    # attempt persisted
    hist = client.get("/api/quizzes", headers=user_a).json()
    assert hist[0]["attempts"] >= 1
    assert hist[0]["best_score"] == 25.0


def test_quiz_answer_storage_and_topic(client, user_a):
    up = _upload_doc(client, user_a, "dbms2.txt")
    quiz = client.post("/api/quizzes/generate", headers=user_a, json={
        "document_id": up["id"], "question_count": 3,
    }).json()
    # answer all with empty answers -> guaranteed 0 correct
    answers = [{"question_id": q["id"], "answer": ""} for q in quiz["questions"]]
    submit = client.post(f"/api/quizzes/{quiz['id']}/submit", headers=user_a,
                         json={"answers": answers, "time_taken_seconds": 10})
    assert submit.status_code == 200
    assert submit.json()["correct"] == 0

    # weak-topics endpoint now reflects a Weak topic
    weak = client.get("/api/weak-topics", headers=user_a).json()
    assert any(t["status"] == "Weak" for t in weak)


def test_exam_simulator(client, user_a):
    onboarding(client, user_a, "User A", subjects=[{"name": "DBMS", "skill_level": "Beginner"}])
    subjects = client.get("/api/users/subjects", headers=user_a).json()
    sid = subjects[0]["id"]
    # attach study material to the subject so exam generation has content
    client.post(
        "/api/documents/upload", headers=user_a,
        files={"file": ("dbms3.txt", SAMPLE, "text/plain")},
        data={"subject_id": sid, "topic_id": 0},
    )
    r = client.post("/api/quizzes/exam", headers=user_a, json={
        "subject_id": sid, "question_count": 3, "duration_minutes": 5, "difficulty": "Medium",
    })
    assert r.status_code == 201, r.text
    assert r.json()["source"] == "exam"
