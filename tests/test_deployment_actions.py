from unittest.mock import MagicMock

import pytest

from app.api import deployments
from app.models import Deployment
from tests.conftest import TestingSessionLocal


@pytest.fixture
def setup(client, monkeypatch):
    docker_mock = MagicMock()
    monkeypatch.setattr(deployments, "docker_service", docker_mock)
    monkeypatch.setattr(deployments.deployment_queue, "enqueue", MagicMock())

    body = {"email": "a@example.com", "password": "StrongPassword123"}
    client.post("/api/v1/auth/register", json=body)
    token = client.post("/api/v1/auth/login", json=body).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    project = client.post("/api/v1/projects", headers=headers, json={"name": "p"})
    url = f"/api/v1/projects/{project.json()['id']}/deployments"
    first = client.post(
        url, headers=headers, json={"repository_url": "https://example.com/a.git"}
    ).json()

    return client, headers, f"{url}/{first['id']}", first, docker_mock


def test_redeploy_copies_the_source(setup):
    client, headers, url, first, _ = setup

    response = client.post(f"{url}/redeploy", headers=headers)

    assert response.status_code == 201
    assert response.json()["id"] != first["id"]
    assert response.json()["repository_url"] == first["repository_url"]


def test_stop_running_deployment(setup):
    client, headers, url, first, docker_mock = setup

    with TestingSessionLocal() as db:
        db.get(Deployment, first["id"]).status = "running"
        db.commit()

    response = client.post(f"{url}/stop", headers=headers)

    assert response.json()["status"] == "stopped"
    docker_mock.get_container.return_value.remove.assert_called_once_with(force=True)


def test_cannot_stop_a_queued_deployment(setup):
    client, headers, url, _, _ = setup

    assert client.post(f"{url}/stop", headers=headers).status_code == 409


def test_logs_are_streamed(setup):
    client, headers, url, _, docker_mock = setup
    container = docker_mock.get_container.return_value
    container.status = "exited"
    container.logs.return_value = b"hello from the app\n"

    response = client.get(f"{url}/logs", headers=headers)

    assert "hello from the app" in response.text
    assert "event: end" in response.text


def test_logs_are_private(setup):
    client, _, url, _, _ = setup
    body = {"email": "b@example.com", "password": "StrongPassword123"}
    client.post("/api/v1/auth/register", json=body)
    token = client.post("/api/v1/auth/login", json=body).json()["access_token"]

    response = client.get(f"{url}/logs", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 404
