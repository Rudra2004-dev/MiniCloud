from unittest.mock import MagicMock

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import select

from app.core.config import settings
from app.models import Deployment, EnvironmentVariable
from app.workers import deployment_worker as worker
from tests.conftest import TestingSessionLocal


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setattr(settings, "ENV_ENCRYPTION_KEY", Fernet.generate_key().decode())


def make_project(client, email="a@example.com"):
    body = {"email": email, "password": "StrongPassword123"}
    client.post("/api/v1/auth/register", json=body)
    token = client.post("/api/v1/auth/login", json=body).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    project = client.post("/api/v1/projects", headers=headers, json={"name": "p"})
    return headers, project.json()["id"]


def test_values_are_encrypted_and_hidden(client):
    headers, project_id = make_project(client)
    url = f"/api/v1/projects/{project_id}/env"

    client.put(url, headers=headers, json={"key": "TOKEN", "value": "old"})
    client.put(url, headers=headers, json={"key": "TOKEN", "value": "secret"})
    listed = client.get(url, headers=headers).json()

    assert [item["key"] for item in listed] == ["TOKEN"]
    assert "secret" not in str(listed)
    with TestingSessionLocal() as db:
        stored = db.scalar(select(EnvironmentVariable)).encrypted_value
    assert stored != "secret"


def test_other_users_cannot_see_variables(client):
    _, project_id = make_project(client)
    other, _ = make_project(client, "b@example.com")

    response = client.get(f"/api/v1/projects/{project_id}/env", headers=other)

    assert response.status_code == 404


def test_worker_passes_variables_to_container(client, monkeypatch):
    headers, project_id = make_project(client)
    client.put(
        f"/api/v1/projects/{project_id}/env",
        headers=headers,
        json={"key": "TOKEN", "value": "secret"},
    )
    with TestingSessionLocal() as db:
        db.add(
            Deployment(
                project_id=project_id,
                repository_url="https://example.com/a.git",
                status="queued",
            )
        )
        db.commit()

    docker_mock = MagicMock()
    docker_mock.start_container.return_value.id = "abc"
    docker_mock.start_container.return_value.status = "running"
    monkeypatch.setattr(worker, "docker_service", docker_mock)
    monkeypatch.setattr(worker, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(worker, "STARTUP_CHECK_SECONDS", 0)

    def fake_clone(url, branch, path):
        path.mkdir(parents=True)
        (path / "Dockerfile").write_text("FROM x\n")

    monkeypatch.setattr(worker, "_clone", fake_clone)

    worker.process_deployment(1)

    options = docker_mock.create_container.call_args.kwargs
    assert options["environment"] == {"TOKEN": "secret"}
