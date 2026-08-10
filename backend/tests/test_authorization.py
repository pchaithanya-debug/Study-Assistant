"""Critical multi-user isolation tests."""
from conftest import onboarding, register_user, auth_headers, login

TXT = b"This is a document about the Waterfall model in software engineering. "
TXT += b"The waterfall model is a sequential software development process. "
TXT += b"Each phase must be completed before the next phase begins."


def _upload(client, headers, name="doc_a.txt"):
    return client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": (name, TXT, "text/plain")},
        data={},
    )


def test_user_a_cannot_see_user_b_documents(client, user_a, user_b):
    da = _upload(client, user_a, "doc_a.txt").json()
    db = _upload(client, user_b, "doc_b.txt").json()

    # User A sees only A's docs
    lista = client.get("/api/documents", headers=user_a).json()
    names = [d["original_name"] for d in lista]
    assert "doc_a.txt" in names
    assert "doc_b.txt" not in names

    # User A cannot fetch User B's document
    assert client.get(f"/api/documents/{db['id']}", headers=user_a).status_code == 404
    # and cannot delete it
    assert client.delete(f"/api/documents/{db['id']}", headers=user_a).status_code == 404


def test_user_a_cannot_see_user_b_conversations(client, user_a, user_b):
    conv_b = client.post("/api/tutor/conversations", headers=user_b).json()
    client.post("/api/tutor/chat", headers=user_b, json={
        "conversation_id": conv_b["id"], "message": "Private message from B",
    })
    list_b = client.get("/api/tutor/conversations", headers=user_b).json()
    list_a = client.get("/api/tutor/conversations", headers=user_a).json()
    assert len(list_a) == 0
    assert any(c["id"] == conv_b["id"] for c in list_b)
    # A cannot fetch B's conversation
    assert client.get(f"/api/tutor/conversations/{conv_b['id']}", headers=user_a).status_code == 404


def test_user_a_cannot_see_user_b_quizzes(client, user_a, user_b):
    # give B a subject to generate a quiz
    onboarding(client, user_b, "User B", subjects=[{"name": "DBMS", "skill_level": "Beginner"}])
    # B uploads material and generates a quiz
    up = _upload(client, user_b, "b_notes.txt").json()
    qz = client.post("/api/quizzes/generate", headers=user_b, json={
        "document_id": up["id"], "question_count": 3, "question_type": "MCQ",
    })
    assert qz.status_code == 201, qz.text
    quiz_b_id = qz.json()["id"]
    assert client.get(f"/api/quizzes/{quiz_b_id}", headers=user_a).status_code == 404
    list_a = client.get("/api/quizzes", headers=user_a).json()
    assert all(q["id"] != quiz_b_id for q in list_a)


def test_user_a_cannot_see_user_b_plans_and_flashcards(client, user_a, user_b):
    onboarding(client, user_b, "User B", subjects=[
        {"name": "Python", "skill_level": "Beginner", "topics": [{"name": "Functions"}, {"name": "Loops"}]},
    ])
    plan_b = client.post("/api/planner/generate", headers=user_b, json={"days": 3})
    assert plan_b.status_code == 201, plan_b.text
    plan_id = plan_b.json()["id"]
    plans_a = client.get("/api/planner", headers=user_a).json()
    assert all(p["id"] != plan_id for p in plans_a)

    # flashcards: B generates from subject
    subj_id = client.get("/api/users/subjects", headers=user_b).json()[0]["id"]
    fcards = client.post("/api/flashcards/generate", headers=user_b, json={
        "subject_id": subj_id, "count": 2,
    })
    assert fcards.status_code == 201, fcards.text
    fc_id = fcards.json()[0]["id"]
    cards_a = client.get("/api/flashcards", headers=user_a).json()
    assert all(c["id"] != fc_id for c in cards_a)


def test_id_manipulation_cannot_expose_other_users_data(client, user_a, user_b):
    onboarding(client, user_a, "User A")
    onboarding(client, user_b, "User B")
    doc_b = _upload(client, user_b, "b_doc.txt").json()

    for path in [
        f"/api/documents/{doc_b['id']}",
        f"/api/documents/{doc_b['id']}/ask",
        f"/api/documents/{doc_b['id']}/summary",
    ]:
        assert client.get(path, headers=user_a).status_code in (404, 405)
    assert client.post(f"/api/documents/{doc_b['id']}/ask", headers=user_a,
                       json={"question": "hi"}).status_code == 404
