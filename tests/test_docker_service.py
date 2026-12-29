from unittest.mock import MagicMock

import pytest
from docker.errors import NotFound

from app.schemas.resources import ContainerResourceConfig
from app.services.docker_service import DockerService


@pytest.fixture
def mock_client():
    return MagicMock()


@pytest.fixture
def service(mock_client):
    return DockerService(client=mock_client)


def test_check_connection(service, mock_client):
    mock_client.ping.return_value = True

    assert service.check_connection() is True
    mock_client.ping.assert_called_once()


def test_list_containers(service, mock_client):
    expected = [MagicMock(), MagicMock()]
    mock_client.containers.list.return_value = expected

    result = service.list_containers(all=True)

    assert result == expected
    mock_client.containers.list.assert_called_once_with(all=True)


def test_create_container(service, mock_client):
    resources = ContainerResourceConfig(
        memory_limit_mb=512,
        cpu_limit=1.0,
        pids_limit=150,
    )

    expected_container = MagicMock()
    mock_client.containers.create.return_value = expected_container

    result = service.create_container(
        image_tag="minicloud/hello-python:dev",
        container_name="test-container",
        resources=resources,
    )

    assert result == expected_container

    mock_client.images.get.assert_called_once_with("minicloud/hello-python:dev")

    mock_client.containers.create.assert_called_once_with(
        image="minicloud/hello-python:dev",
        name="test-container",
        detach=True,
        init=True,
        mem_limit="512m",
        nano_cpus=1_000_000_000,
        pids_limit=150,
        read_only=True,
        cap_drop=["ALL"],
        security_opt=["no-new-privileges:true"],
        labels={"managed-by": "minicloud"},
    )


def test_create_container_rejects_empty_image(service, mock_client):
    with pytest.raises(ValueError, match="Image tag cannot be empty"):
        service.create_container("", "test-container")

    mock_client.containers.create.assert_not_called()


def test_start_container(service, mock_client):
    container = MagicMock()
    mock_client.containers.get.return_value = container

    result = service.start_container("container-id")

    container.start.assert_called_once()
    container.reload.assert_called_once()
    assert result == container


def test_stop_container(service, mock_client):
    container = MagicMock()
    mock_client.containers.get.return_value = container

    result = service.stop_container("container-id", timeout=10)

    container.stop.assert_called_once_with(timeout=10)
    container.reload.assert_called_once()
    assert result == container


def test_remove_container(service, mock_client):
    container = MagicMock()
    mock_client.containers.get.return_value = container

    service.remove_container("container-id")

    container.remove.assert_called_once()


def test_get_container_stats(service, mock_client):
    container = MagicMock()
    container.id = "container-id"
    container.name = "test-container"
    container.status = "running"

    container.stats.return_value = {
        "memory_stats": {
            "usage": 100 * 1024 * 1024,
            "limit": 256 * 1024 * 1024,
            "stats": {
                "inactive_file": 20 * 1024 * 1024,
            },
        },
        "cpu_stats": {
            "cpu_usage": {"total_usage": 150},
            "system_cpu_usage": 2000,
            "online_cpus": 2,
        },
        "precpu_stats": {
            "cpu_usage": {"total_usage": 100},
            "system_cpu_usage": 1000,
        },
    }

    mock_client.containers.get.return_value = container

    result = service.get_container_stats("container-id")

    assert result["container_id"] == "container-id"
    assert result["name"] == "test-container"
    assert result["status"] == "running"
    assert result["memory_usage_mb"] == 80
    assert result["memory_limit_mb"] == 256
    assert result["memory_percent"] == 31.25
    assert result["cpu_percent"] == 10

    container.reload.assert_called_once()


def test_get_container_not_found(service, mock_client):
    mock_client.containers.get.side_effect = NotFound("Container not found")

    with pytest.raises(NotFound):
        service.get_container("unknown-container")
