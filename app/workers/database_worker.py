import logging

from docker.errors import DockerException
from rq import get_current_job

from app.core.encryption import decrypt
from app.db.session import SessionLocal
from app.models.managed_database import ManagedDatabase
from app.services import database_service

logger = logging.getLogger(__name__)


def _set_status(database_id: int, status: str, error: str | None = None) -> bool:
    """Update the record. Returns False if it was deleted in the meantime."""
    with SessionLocal() as db:
        database = db.get(ManagedDatabase, database_id)

        if database is None:
            return False

        database.status = status
        database.error_message = error
        db.commit()
        return True


def provision_database(database_id: int) -> str:
    with SessionLocal() as db:
        database = db.get(ManagedDatabase, database_id)

        if database is None:
            return "not_found"
        if database.status not in {"queued", "provisioning"}:
            return "skipped"

        project_id = database.project_id
        encrypted_password = database.encrypted_password
        database.status = "provisioning"
        db.commit()

    try:
        password = decrypt(encrypted_password)
        database_service.start_postgres(database_id, project_id, password)
    except Exception as exc:
        logger.exception("Database %s failed.", database_id)

        try:
            database_service.remove_container(database_id)
        except DockerException:
            logger.exception("Could not clean up database %s", database_id)

        job = get_current_job()
        will_retry = job is not None and bool(job.retries_left)
        status = "queued" if will_retry else "failed"
        _set_status(database_id, status, str(exc)[:4000])
        raise

    if not _set_status(database_id, "running"):
        database_service.remove_database(database_id)
        return "deleted"

    return "running"
