import os
import sys
import tempfile

os.environ["AI_PROVIDER"] = "mock"
os.environ["SECRET_KEY"] = "test-secret"
tmpdir = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(tmpdir, 'test.db')}"
os.environ["UPLOAD_DIR"] = os.path.join(tmpdir, "uploads")

import pytest
from fastapi.testclient import TestClient

from app.core.database import init_db, SessionLocal, engine, Base
from app.main import app


@pytest.fixture()
def client():
    init_db()
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def _clean_db(client):
    import app.models  # noqa: F401  register all mappers
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    from app.rag.vector_store import reset_vector_store
    reset_vector_store()
    from app.ai import reset_provider
    reset_provider()
    yield


@pytest.fixture()
def db():
    db = SessionLocal()
    yield db
    db.close()


def register_user(client, email, password="test1234", full_name="Tester"):
    r = client.post("/api/auth/register", json={
        "email": email, "password": password, "full_name": full_name,
    })
    return r


def login(client, email, password="test1234"):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    return r


def auth_headers(client, email, password="test1234"):
    token = login(client, email, password).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def user_a(client):
    register_user(client, "usera@test.com", full_name="User A")
    return auth_headers(client, "usera@test.com")


@pytest.fixture
def user_b(client):
    register_user(client, "userb@test.com", full_name="User B")
    return auth_headers(client, "userb@test.com")


def onboarding(client, headers, name, subjects=None):
    payload = {
        "name": name,
        "education_level": "B.Tech",
        "learning_style": "Visual",
        "target_score": 85,
        "exam_date": "2026-12-31",
        "daily_study_minutes": 120,
        "subjects": subjects or [{"name": "Python", "skill_level": "Beginner"}],
    }
    return client.post("/api/users/onboarding", json=payload, headers=headers)
