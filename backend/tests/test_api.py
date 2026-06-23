"""
Unit tests for ProjectHub API.
Uses in-memory SQLite — no Postgres needed.
Run: pytest tests/ -v
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base, get_db
from app.main import app

# ── Test DB setup ─────────────────────────────────────────────────────────
SQLALCHEMY_TEST_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_TEST_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    return TestClient(app)


# ── Helpers ───────────────────────────────────────────────────────────────
def seed_admin(client: TestClient):
    client.post("/seed")
    r = client.post("/api/v1/auth/login", json={"email": "admin@projecthub.dev", "password": "admin123"})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def create_dev_user(client, token):
    r = client.post(
        "/api/v1/users/",
        json={"name": "Dev User", "email": "dev@test.com", "password": "pass123", "role": "developer"},
        headers=auth_headers(token),
    )
    assert r.status_code == 201
    return r.json()


# ── Auth tests ────────────────────────────────────────────────────────────
class TestAuth:
    def test_seed_and_login(self, client):
        r = client.post("/seed")
        assert r.status_code == 200

        r = client.post("/api/v1/auth/login", json={"email": "admin@projecthub.dev", "password": "admin123"})
        assert r.status_code == 200
        data = r.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_login_wrong_password(self, client):
        client.post("/seed")
        r = client.post("/api/v1/auth/login", json={"email": "admin@projecthub.dev", "password": "wrong"})
        assert r.status_code == 401

    def test_login_unknown_email(self, client):
        r = client.post("/api/v1/auth/login", json={"email": "nobody@test.com", "password": "pass"})
        assert r.status_code == 401

    def test_protected_requires_token(self, client):
        r = client.get("/api/v1/users/")
        assert r.status_code in (401, 403)  # HTTPBearer returns 403 when no creds

    def test_invalid_token_rejected(self, client):
        r = client.get("/api/v1/users/", headers={"Authorization": "Bearer badtoken"})
        assert r.status_code == 401


# ── User tests ────────────────────────────────────────────────────────────
class TestUsers:
    def test_create_user_as_admin(self, client):
        token = seed_admin(client)
        r = client.post(
            "/api/v1/users/",
            json={"name": "Alice", "email": "alice@test.com", "password": "pass123", "role": "developer"},
            headers=auth_headers(token),
        )
        assert r.status_code == 201
        data = r.json()
        assert data["email"] == "alice@test.com"
        assert data["role"] == "developer"
        assert "hashed_password" not in data

    def test_create_user_duplicate_email(self, client):
        token = seed_admin(client)
        payload = {"name": "Bob", "email": "bob@test.com", "password": "pass123", "role": "developer"}
        client.post("/api/v1/users/", json=payload, headers=auth_headers(token))
        r = client.post("/api/v1/users/", json=payload, headers=auth_headers(token))
        assert r.status_code == 409

    def test_create_user_as_developer_forbidden(self, client):
        token = seed_admin(client)
        dev = create_dev_user(client, token)
        r_login = client.post("/api/v1/auth/login", json={"email": "dev@test.com", "password": "pass123"})
        dev_token = r_login.json()["access_token"]

        r = client.post(
            "/api/v1/users/",
            json={"name": "X", "email": "x@test.com", "password": "pass123", "role": "developer"},
            headers=auth_headers(dev_token),
        )
        assert r.status_code == 403

    def test_list_users(self, client):
        token = seed_admin(client)
        r = client.get("/api/v1/users/", headers=auth_headers(token))
        assert r.status_code == 200
        data = r.json()
        assert "items" in data
        assert data["total"] >= 1

    def test_get_me(self, client):
        token = seed_admin(client)
        r = client.get("/api/v1/users/me", headers=auth_headers(token))
        assert r.status_code == 200
        assert r.json()["email"] == "admin@projecthub.dev"

    def test_get_user_not_found(self, client):
        token = seed_admin(client)
        r = client.get("/api/v1/users/9999", headers=auth_headers(token))
        assert r.status_code == 404


# ── Project tests ─────────────────────────────────────────────────────────
class TestProjects:
    def test_create_project(self, client):
        token = seed_admin(client)
        r = client.post(
            "/api/v1/projects/",
            json={"name": "Project Alpha", "description": "First project"},
            headers=auth_headers(token),
        )
        assert r.status_code == 201
        data = r.json()
        assert data["name"] == "Project Alpha"
        assert data["creator"]["email"] == "admin@projecthub.dev"

    def test_list_projects_paginated(self, client):
        token = seed_admin(client)
        for i in range(5):
            client.post("/api/v1/projects/", json={"name": f"Project {i}"}, headers=auth_headers(token))

        r = client.get("/api/v1/projects/?page=1&page_size=3", headers=auth_headers(token))
        assert r.status_code == 200
        data = r.json()
        assert data["total"] == 5
        assert len(data["items"]) == 3
        assert data["pages"] == 2

    def test_update_project(self, client):
        token = seed_admin(client)
        r = client.post("/api/v1/projects/", json={"name": "Old Name"}, headers=auth_headers(token))
        pid = r.json()["id"]

        r = client.patch(f"/api/v1/projects/{pid}", json={"name": "New Name"}, headers=auth_headers(token))
        assert r.status_code == 200
        assert r.json()["name"] == "New Name"

    def test_delete_project(self, client):
        token = seed_admin(client)
        r = client.post("/api/v1/projects/", json={"name": "To Delete"}, headers=auth_headers(token))
        pid = r.json()["id"]

        r = client.delete(f"/api/v1/projects/{pid}", headers=auth_headers(token))
        assert r.status_code == 204

        r = client.get(f"/api/v1/projects/{pid}", headers=auth_headers(token))
        assert r.status_code == 404

    def test_developer_cannot_delete_others_project(self, client):
        admin_token = seed_admin(client)
        r = client.post("/api/v1/projects/", json={"name": "Admin Project"}, headers=auth_headers(admin_token))
        pid = r.json()["id"]

        create_dev_user(client, admin_token)
        dev_login = client.post("/api/v1/auth/login", json={"email": "dev@test.com", "password": "pass123"})
        dev_token = dev_login.json()["access_token"]

        r = client.delete(f"/api/v1/projects/{pid}", headers=auth_headers(dev_token))
        assert r.status_code == 403


# ── Task tests ────────────────────────────────────────────────────────────
class TestTasks:
    def _setup(self, client):
        token = seed_admin(client)
        r = client.post("/api/v1/projects/", json={"name": "Test Project"}, headers=auth_headers(token))
        pid = r.json()["id"]
        dev = create_dev_user(client, token)
        return token, pid, dev["id"]

    def test_create_task(self, client):
        token, pid, uid = self._setup(client)
        r = client.post(
            "/api/v1/tasks/",
            json={"title": "Fix bug", "project_id": pid, "assigned_to": uid},
            headers=auth_headers(token),
        )
        assert r.status_code == 201
        data = r.json()
        assert data["title"] == "Fix bug"
        assert data["status"] == "todo"
        assert data["assignee"]["id"] == uid

    def test_list_tasks_filter_by_project(self, client):
        token, pid, uid = self._setup(client)
        r2 = client.post("/api/v1/projects/", json={"name": "Other Project"}, headers=auth_headers(token))
        pid2 = r2.json()["id"]

        client.post("/api/v1/tasks/", json={"title": "T1", "project_id": pid}, headers=auth_headers(token))
        client.post("/api/v1/tasks/", json={"title": "T2", "project_id": pid}, headers=auth_headers(token))
        client.post("/api/v1/tasks/", json={"title": "T3", "project_id": pid2}, headers=auth_headers(token))

        r = client.get(f"/api/v1/tasks/?project_id={pid}", headers=auth_headers(token))
        assert r.status_code == 200
        assert r.json()["total"] == 2

    def test_list_tasks_filter_by_status(self, client):
        token, pid, _ = self._setup(client)
        r1 = client.post("/api/v1/tasks/", json={"title": "T1", "project_id": pid, "status": "todo"}, headers=auth_headers(token))
        r2 = client.post("/api/v1/tasks/", json={"title": "T2", "project_id": pid, "status": "done"}, headers=auth_headers(token))
        t2_id = r2.json()["id"]

        r = client.get("/api/v1/tasks/?status=done", headers=auth_headers(token))
        assert r.json()["total"] == 1

    def test_assign_task(self, client):
        token, pid, uid = self._setup(client)
        r = client.post("/api/v1/tasks/", json={"title": "Unassigned", "project_id": pid}, headers=auth_headers(token))
        tid = r.json()["id"]

        r = client.post(f"/api/v1/tasks/{tid}/assign", json={"assigned_to": uid}, headers=auth_headers(token))
        assert r.status_code == 200
        assert r.json()["assignee"]["id"] == uid

    def test_update_task_status(self, client):
        token, pid, _ = self._setup(client)
        r = client.post("/api/v1/tasks/", json={"title": "Task", "project_id": pid}, headers=auth_headers(token))
        tid = r.json()["id"]

        r = client.patch(f"/api/v1/tasks/{tid}/status", json={"status": "in_progress"}, headers=auth_headers(token))
        assert r.status_code == 200
        assert r.json()["status"] == "in_progress"

    def test_create_task_invalid_project(self, client):
        token = seed_admin(client)
        r = client.post("/api/v1/tasks/", json={"title": "T", "project_id": 9999}, headers=auth_headers(token))
        assert r.status_code == 404

    def test_delete_task(self, client):
        token, pid, _ = self._setup(client)
        r = client.post("/api/v1/tasks/", json={"title": "Delete me", "project_id": pid}, headers=auth_headers(token))
        tid = r.json()["id"]

        r = client.delete(f"/api/v1/tasks/{tid}", headers=auth_headers(token))
        assert r.status_code == 204
