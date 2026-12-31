from pathlib import Path
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.models import Deployment, Project, User
from app.workers import deployment_worker as worker


@pytest.fixture
def sessions(monkeypatch):
    engine = create_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)

    with factory() as db:
        user = User(email="a@example.com", hashed_password="x")
        project = Project(name="demo", owner=user)
        db.add(
            Deployment(
                project=project,
                repository_url="https://example.com/app.git",
                status="queued",
            )
        )
        db.commit()

    monkeypatch.setattr(worker, "SessionLocal", factory)
    monkeypatch.setattr(worker, "STARTUP_CHECK_SECONDS", 0)
    return factory


@pytest.fixture
def docker_mock(monkeypatch):
    mock = MagicMock()
    mock.create_container.return_value.id = "abc"
    mock.start_container.return_value.id = "abc"
    mock.start_container.return_value.status = "running"
    monkeypatch.setattr(worker, "docker_service", mock)
    return mock


def fake_clone(repository_url, branch, destination):
    destination.mkdir(parents=True)
    (Path(destination) / "Dockerfile").write_text("FROM python:3.13-slim\n")


def load(sessions):
    with sessions() as db:
        return db.get(Deployment, 1)


def test_successful_deployment(sessions, docker_mock, monkeypatch):
    monkeypatch.setattr(worker, "_clone", fake_clone)

    worker.process_deployment(1)

    assert load(sessions).status == "running"
    assert load(sessions).container_id == "abc"


def test_missing_dockerfile_fails(sessions, docker_mock, monkeypatch):
    monkeypatch.setattr(worker, "_clone", lambda url, branch, path: path.mkdir())

    worker.process_deployment(1)

    assert load(sessions).status == "failed"
    assert "Dockerfile" in load(sessions).error_message


def test_crashing_container_fails(sessions, docker_mock, monkeypatch):
    monkeypatch.setattr(worker, "_clone", fake_clone)
    container = docker_mock.start_container.return_value
    container.status = "exited"
    container.logs.return_value = b"boom"

    worker.process_deployment(1)

    assert load(sessions).status == "failed"
    assert "boom" in load(sessions).error_message


@pytest.mark.parametrize(("retries_left", "expected"), [(2, "queued"), (0, "failed")])
def test_temporary_error(sessions, docker_mock, monkeypatch, retries_left, expected):
    monkeypatch.setattr(worker, "_clone", fake_clone)
    monkeypatch.setattr(
        worker, "get_current_job", lambda: MagicMock(retries_left=retries_left)
    )
    docker_mock.build_image.side_effect = RuntimeError("network down")

    with pytest.raises(RuntimeError):
        worker.process_deployment(1)

    assert load(sessions).status == expected
