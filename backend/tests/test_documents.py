from conftest import onboarding

SAMPLE = b"Recursion is a technique where a function calls itself. "
SAMPLE += b"A recursive function has a base case and a recursive case. "
SAMPLE += b"The base case stops the recursion. The recursive case calls the function again. "
SAMPLE += b"The factorial of n is the product of all positive integers up to n. "
SAMPLE += b"Recursion is commonly used to solve divide and conquer problems. "
SAMPLE += b"The call stack stores information about each active function call. "
SAMPLE += b"Tail recursion is a special case where the recursive call is the last operation. "


def test_upload_txt_process(client, user_a):
    r = client.post(
        "/api/documents/upload", headers=user_a,
        files={"file": ("notes.txt", SAMPLE, "text/plain")},
        data={"subject_id": 0, "topic_id": 0},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "ready"

    doc = client.get(f"/api/documents/{body['id']}", headers=user_a).json()
    assert doc["original_name"] == "notes.txt"


def test_upload_rejects_unsupported(client, user_a):
    r = client.post(
        "/api/documents/upload", headers=user_a,
        files={"file": ("evil.exe", b"MZ", "application/octet-stream")},
    )
    assert r.status_code == 400


def test_ask_document(client, user_a):
    up = client.post(
        "/api/documents/upload", headers=user_a,
        files={"file": ("recursion.txt", SAMPLE, "text/plain")},
    ).json()
    assert up["status"] == "ready"
    r = client.post(f"/api/documents/{up['id']}/ask", headers=user_a,
                    json={"question": "What is recursion?"})
    assert r.status_code == 200
    assert r.json()["answer"]


def test_document_summary(client, user_a):
    up = client.post(
        "/api/documents/upload", headers=user_a,
        files={"file": ("sum.txt", SAMPLE, "text/plain")},
    ).json()
    r = client.post(f"/api/documents/{up['id']}/summary", headers=user_a, json={"style": "quick"})
    assert r.status_code == 200
    assert r.json()["summary"]


def test_delete_document(client, user_a):
    up = client.post(
        "/api/documents/upload", headers=user_a,
        files={"file": ("del.txt", SAMPLE, "text/plain")},
    ).json()
    assert client.delete(f"/api/documents/{up['id']}", headers=user_a).status_code == 204
    assert client.get(f"/api/documents/{up['id']}", headers=user_a).status_code == 404


def test_rag_isolation(client, user_a, user_b):
    client.post(
        "/api/documents/upload", headers=user_a,
        files={"file": ("a_notes.txt", b"Secret material only for user A. Quantum encryption details.", "text/plain")},
    ).json()
    up_b = client.post(
        "/api/documents/upload", headers=user_b,
        files={"file": ("b_notes.txt", b"User B personal notes about biology. Cell structure.", "text/plain")},
    ).json()

    # Ask A's document as B -> must 404 (document not owned)
    r = client.post(f"/api/documents/{up_b['id']}/ask", headers=user_a, json={"question": "cells"})
    assert r.status_code == 404

    # Retrieval through tutor for A must not surface B's doc
    conv = client.post("/api/tutor/conversations", headers=user_a).json()
    resp = client.post("/api/tutor/chat", headers=user_a, json={
        "conversation_id": conv["id"],
        "message": "What is in my biology notes?",
    }).json()
    # Even if B's content is irrelevant, A's tutor response must never cite B's document id.
    for src in resp.get("sources", []):
        assert src["document_id"] != up_b["id"]
