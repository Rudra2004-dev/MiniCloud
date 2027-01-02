from unittest.mock import MagicMock

import pytest
from cryptography.fernet import Fernet

from app.api import databases
from app.core.config import settings
from app.services import database_service
from app.workers import database_worker
from tests.conftest import TestingSessionLocal


@pytest.fixture
def docker_mock(monkeypatch):
    mock = MagicMock()
    container = mock.client.containers.create.return_value
    container.status = "running"
    container.exec_run.return_value.exit_code = 0
    monkeypatch.setattr(database_service, "docker_service", mock)
    monkeypatch.setattr(database_worker, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(databases.deployment_queue, "enqueue", MagicMock())
    monkeypatch.setattr(settings, "ENV_ENCRYPTION_KEY", Fernet.generate_key().decode())
    return mock


def make_project(client, email="a@example.com"):
    body = {"email": email, "password": "StrongPassword123"}
    client.post("/api/v1/auth/register", json=body)
    token = client.post("/api/v1/auth/login", json=body).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    project = client.post("/api/v1/projects", headers=headers, json={"name": "p"})
    return headers, f"/api/v1/projects/{project.json()['id']}"


def test_create_and_provision(client, docker_mock):
    headers, project = make_project(client)
    url = f"{project}/databases"

    created = client.post(url, headers=headers, json={"engine": "postgres"})

    assert created.status_code == 201
    assert "password" not in str(created.json())
    assert database_worker.provision_database(created.json()["id"]) == "running"
    assert client.get(url, headers=headers).json()[0]["status"] == "running"
    options = docker_mock.client.containers.create.call_args.kwargs
    assert "ports" not in options
    assert options["network"].startswith("minicloud-project-")


def test_only_one_per_project(client, docker_mock):
    headers, project = make_project(client)
    client.post(f"{project}/databases", headers=headers, json={})

    response = client.post(f"{project}/databases", headers=headers, json={})

    assert response.status_code == 409


def test_other_users_cannot_delete(client, docker_mock):
    headers, project = make_project(client)
    database = client.post(f"{project}/databases", headers=headers, json={}).json()
    other, _ = make_project(client, "b@example.com")

    response = client.delete(f"{project}/databases/{database['id']}", headers=other)

    assert response.status_code == 404
    docker_mock.get_container.assert_not_called()


def test_deleting_the_project_removes_data(client, docker_mock):
    headers, project = make_project(client)
    client.post(f"{project}/databases", headers=headers, json={})

    assert client.delete(project, headers=headers).status_code == 204
    docker_mock.client.volumes.get.return_value.remove.assert_called_once()
