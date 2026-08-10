from conftest import onboarding

SAMPLE = b"Photosynthesis converts light energy into chemical energy. "
SAMPLE += b"Chlorophyll absorbs light and is found in chloroplasts. "
SAMPLE += b"Glucose is the main product of photosynthesis. "


def test_flashcard_generation_and_review(client, user_a):
    onboarding(client, user_a, "User A", subjects=[{"name": "Biology", "skill_level": "Beginner"}])
    up = client.post(
        "/api/documents/upload", headers=user_a,
        files={"file": ("bio.txt", SAMPLE, "text/plain")},
    ).json()
    r = client.post("/api/flashcards/generate", headers=user_a, json={
        "document_id": up["id"], "count": 3,
    })
    assert r.status_code == 201, r.text
    cards = r.json()
    assert len(cards) >= 1

    card_id = cards[0]["id"]
    review = client.post(f"/api/flashcards/{card_id}/review", headers=user_a, json={"rating": "good"})
    assert review.status_code == 200
    assert review.json()["review_count"] == 1

    # review again with easy -> interval grows
    r2 = client.post(f"/api/flashcards/{card_id}/review", headers=user_a, json={"rating": "easy"})
    assert r2.json()["interval_days"] >= 1

    # due flashcards should no longer include this card immediately
    due = client.get("/api/flashcards/due", headers=user_a).json()
    assert all(c["id"] != card_id for c in due)


def test_flashcards_from_quiz_mistakes(client, user_a):
    onboarding(client, user_a, "User A", subjects=[{"name": "Biology", "skill_level": "Beginner"}])
    up = client.post(
        "/api/documents/upload", headers=user_a,
        files={"file": ("bio2.txt", SAMPLE, "text/plain")},
    ).json()
    quiz = client.post("/api/quizzes/generate", headers=user_a, json={
        "document_id": up["id"], "question_count": 3,
    }).json()
    answers = []
    for q in quiz["questions"]:
        wrong = [o for o in q["options"] if o != q["options"][0]]
        answers.append({"question_id": q["id"], "answer": wrong[0] if wrong else ""})
    client.post(f"/api/quizzes/{quiz['id']}/submit", headers=user_a,
                json={"answers": answers, "time_taken_seconds": 5})

    r = client.post("/api/flashcards/generate-from-mistakes", headers=user_a)
    assert r.status_code == 200
    assert len(r.json()) >= 1
