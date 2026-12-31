import logging
import subprocess
import tempfile
from pathlib import Path

from docker.errors import DockerException

from app.db.session import SessionLocal
from app.models.deployment import Deployment
from app.services.docker_service import docker_service

logger = logging.getLogger(__name__)

GIT_CLONE_TIMEOUT_SECONDS = 180


def process_deployment(deployment_id: int) -> dict[str, int | str]:
    """Clone, build, and start a deployment."""

    logger.info("Processing deployment %s", deployment_id)

    with SessionLocal() as db:
        deployment = db.get(Deployment, deployment_id)

        if deployment is None:
            logger.warning("Deployment %s does not exist.", deployment_id)
            return {
                "deployment_id": deployment_id,
                "status": "not_found",
            }

        if deployment.status not in {"queued", "pending", "processing"}:
            logger.warning(
                "Deployment %s cannot be processed. Status: %s",
                deployment_id,
                deployment.status,
            )
            return {
                "deployment_id": deployment_id,
                "status": "skipped",
            }

        repository_url = deployment.repository_url
        branch = deployment.branch

        deployment.status = "processing"
        deployment.error_message = None
        db.commit()

    image_tag = f"minicloud/deployment-{deployment_id}:latest"
    container_name = f"minicloud-deployment-{deployment_id}"

    container_id = None

    try:
        with tempfile.TemporaryDirectory(prefix="minicloud-") as temp_dir:
            build_path = Path(temp_dir) / "source"

            logger.info(
                "Cloning repository for deployment %s",
                deployment_id,
            )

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
                    str(build_path),
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=GIT_CLONE_TIMEOUT_SECONDS,
                shell=False,
            )

            if not (build_path / "Dockerfile").is_file():
                raise ValueError("Repository must contain a Dockerfile at its root.")

            logger.info("Building image %s", image_tag)

            docker_service.build_image(
                context_path=str(build_path),
                image_tag=image_tag,
            )

        logger.info("Creating container %s", container_name)

        container = docker_service.create_container(
            image_tag=image_tag,
            container_name=container_name,
        )

        container_id = container.id

        logger.info("Starting container %s", container_id)

        container = docker_service.start_container(container_id)

        with SessionLocal() as db:
            deployment = db.get(Deployment, deployment_id)

            if deployment is None:
                raise RuntimeError("Deployment record disappeared during processing.")

            deployment.image = image_tag
            deployment.container_id = container.id
            deployment.status = "running"
            deployment.error_message = None

            db.commit()

        logger.info(
            "Deployment %s started successfully.",
            deployment_id,
        )

        return {
            "deployment_id": deployment_id,
            "status": "running",
            "container_id": container.id,
        }

    except Exception as exc:
        logger.exception(
            "Deployment %s failed.",
            deployment_id,
        )

        if container_id is not None:
            try:
                docker_service.remove_container(container_id)
            except DockerException:
                logger.exception(
                    "Could not clean up container %s",
                    container_id,
                )

        with SessionLocal() as db:
            deployment = db.get(Deployment, deployment_id)

            if deployment is not None:
                deployment.error_message = str(exc)[:4000]
                db.commit()

        # Important: re-raise so RQ can retry this job in Step 6.
        raise
