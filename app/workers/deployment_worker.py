import logging

from app.db.session import SessionLocal
from app.models.deployment import Deployment

logger = logging.getLogger(__name__)


def process_deployment(deployment_id: int) -> dict[str, int | str]:
    """
    Process a deployment job received from the RQ queue.

    Docker image building and container startup will be added in Step 5.
    """

    logger.info("Processing deployment %s", deployment_id)

    with SessionLocal() as db:
        deployment = db.get(Deployment, deployment_id)

        if deployment is None:
            logger.warning(
                "Deployment %s does not exist.",
                deployment_id,
            )
            return {
                "deployment_id": deployment_id,
                "status": "not_found",
            }

        if deployment.status not in {"queued", "pending"}:
            logger.warning(
                "Deployment %s cannot be processed. Current status: %s",
                deployment_id,
                deployment.status,
            )
            return {
                "deployment_id": deployment_id,
                "status": "skipped",
            }

        deployment.status = "processing"
        deployment.error_message = None

        db.commit()

        logger.info(
            "Deployment %s is now processing.",
            deployment_id,
        )

        return {
            "deployment_id": deployment_id,
            "status": "processing",
        }
