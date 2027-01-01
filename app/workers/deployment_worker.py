import logging
import subprocess
import tempfile
import time
from pathlib import Path

from docker.errors import DockerException, NotFound
from rq import get_current_job
from sqlalchemy import select

from app.core.config import settings
from app.core.encryption import decrypt
from app.db.session import SessionLocal
from app.models.deployment import Deployment
from app.services.docker_service import docker_service
from app.services.routing import detect_port, public_url, traefik_labels

logger = logging.getLogger(__name__)

GIT_CLONE_TIMEOUT_SECONDS = 180
STARTUP_CHECK_SECONDS = 3


def _update_deployment(deployment_id: int, **fields) -> None:
    with SessionLocal() as db:
        deployment = db.get(Deployment, deployment_id)

        if deployment is None:
            raise RuntimeError("Deployment record disappeared during processing.")

        for name, value in fields.items():
            setattr(deployment, name, value)

        db.commit()


def _remove_container(name: str) -> None:
    """Force-remove a container if it exists, including one from an earlier attempt."""
    try:
        docker_service.get_container(name).remove(force=True)
    except NotFound:
        pass


def _clone(repository_url: str, branch: str, destination: Path) -> None:
    try:
        subprocess.run(
            [
                "git",
                "clone",
                "--depth",
                "1",
                "--branch",
                branch,
                "--",
                repository_url,
                str(destination),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=GIT_CLONE_TIMEOUT_SECONDS,
        )
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"git clone failed: {exc.stderr.strip()}") from exc


def _stop_older_deployments(deployment_id: int) -> None:
    """Remove earlier containers of the same project, so only one serves traffic."""
    with SessionLocal() as db:
        current = db.get(Deployment, deployment_id)
        older = db.scalars(
            select(Deployment).where(
                Deployment.project_id == current.project_id,
                Deployment.id < deployment_id,
                Deployment.status == "running",
            )
        ).all()

        for deployment in older:
            try:
                _remove_container(f"minicloud-deployment-{deployment.id}")
            except DockerException:
                logger.exception("Could not stop deployment %s", deployment.id)
                continue

            deployment.status = "stopped"
            deployment.url = None

        db.commit()


def process_deployment(deployment_id: int) -> dict[str, int | str]:
    """Clone, build, and start a deployment."""

    with SessionLocal() as db:
        deployment = db.get(Deployment, deployment_id)

        if deployment is None:
            logger.warning("Deployment %s does not exist.", deployment_id)
            return {"deployment_id": deployment_id, "status": "not_found"}

        if deployment.status not in {"queued", "pending", "processing"}:
            return {"deployment_id": deployment_id, "status": "skipped"}

        repository_url = deployment.repository_url
        branch = deployment.branch
        custom_domain = deployment.project.custom_domain
        variables = [
            (variable.key, variable.encrypted_value)
            for variable in deployment.project.environment_variables
        ]

        deployment.status = "processing"
        deployment.error_message = None
        db.commit()

    image_tag = f"minicloud/deployment-{deployment_id}:latest"
    container_name = f"minicloud-deployment-{deployment_id}"

    try:
        with tempfile.TemporaryDirectory(prefix="minicloud-") as temp_dir:
            build_path = Path(temp_dir) / "source"

            logger.info("Cloning repository for deployment %s", deployment_id)
            _clone(repository_url, branch, build_path)

            if not (build_path / "Dockerfile").is_file():
                raise ValueError("Repository must contain a Dockerfile at its root.")

            logger.info("Building image %s", image_tag)
            image = docker_service.build_image(str(build_path), image_tag)

        environment = {key: decrypt(value) for key, value in variables}

        _remove_container(container_name)
        container = docker_service.create_container(
            image_tag,
            container_name,
            labels=traefik_labels(deployment_id, detect_port(image), custom_domain),
            network=settings.APP_NETWORK,
            environment=environment,
        )
        container = docker_service.start_container(container.id)

        # A container can start and then crash straight away.
        time.sleep(STARTUP_CHECK_SECONDS)
        container.reload()

        if container.status != "running":
            output = container.logs(tail=20).decode("utf-8", errors="replace")
            raise ValueError(f"Container stopped right after starting:\n{output}")

        _update_deployment(
            deployment_id,
            image=image_tag,
            container_id=container.id,
            status="running",
            url=public_url(deployment_id),
            error_message=None,
        )

    except Exception as exc:
        logger.exception("Deployment %s failed.", deployment_id)

        try:
            _remove_container(container_name)
        except DockerException:
            logger.exception("Could not clean up container %s", container_name)

        # A ValueError means the app itself is wrong, so retrying will not help.
        job = get_current_job()
        permanent = isinstance(exc, ValueError)
        will_retry = not permanent and job is not None and bool(job.retries_left)

        _update_deployment(
            deployment_id,
            status="queued" if will_retry else "failed",
            error_message=str(exc)[:4000],
        )

        if permanent:
            return {"deployment_id": deployment_id, "status": "failed"}

        raise

    _stop_older_deployments(deployment_id)

    return {"deployment_id": deployment_id, "status": "running"}
