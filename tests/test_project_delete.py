from unittest.mock import MagicMock

from app.api import projects
from app.core.queue import deployment_queue


def test_delete_project_removes_containers(client, monkeypatch):
    docker_mock = MagicMock()
    monkeypatch.setattr(projects, "docker_service", docker_mock)
    monkeypatch.setattr(deployment_queue, "enqueue", MagicMock())

    body = {"email": "a@example.com", "password": "StrongPassword123"}
    client.post("/api/v1/auth/register", json=body)
    token = client.post("/api/v1/auth/login", json=body).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    project = client.post("/api/v1/projects", headers=headers, json={"name": "p"})
    url = f"/api/v1/projects/{project.json()['id']}"
    deployment = client.post(
        f"{url}/deployments",
        headers=headers,
        json={"repository_url": "https://example.com/app.git"},
    ).json()

    assert client.delete(url, headers=headers).status_code == 204

    docker_mock.get_container.assert_called_once_with(
        f"minicloud-deployment-{deployment['id']}"
    )
    docker_mock.get_container.return_value.remove.assert_called_once_with(force=True)
