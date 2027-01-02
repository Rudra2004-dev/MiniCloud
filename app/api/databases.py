import secrets

from docker.errors import DockerException
from fastapi import APIRouter, Depends, HTTPException, Response, status
from redis.exceptions import RedisError
from rq import Retry
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.projects import get_project
from app.core.encryption import encrypt
from app.core.queue import deployment_queue
from app.db.session import get_db
from app.models.managed_database import ManagedDatabase
from app.models.user import User
from app.schemas.database import DatabaseCreate, DatabaseRead
from app.services import database_service

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/databases",
    tags=["Databases"],
)


@router.get("", response_model=list[DatabaseRead])
def list_databases(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_project(project_id, db, current_user)

    return db.scalars(
        select(ManagedDatabase)
        .where(ManagedDatabase.project_id == project.id)
        .order_by(ManagedDatabase.id)
    ).all()


@router.post("", response_model=DatabaseRead, status_code=status.HTTP_201_CREATED)
def create_database(
    project_id: int,
    data: DatabaseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_project(project_id, db, current_user)

    try:
        encrypted_password = encrypt(secrets.token_urlsafe(24))
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Encryption key is missing or invalid.",
        ) from exc

    database = ManagedDatabase(
        project_id=project.id,
        engine=data.engine,
        encrypted_password=encrypted_password,
    )
    db.add(database)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This project already has that database.",
        ) from exc

    db.refresh(database)

    try:
        deployment_queue.enqueue(
            "app.workers.database_worker.provision_database",
            database.id,
            retry=Retry(max=2, interval=[10, 30]),
        )
    except RedisError as exc:
        db.delete(database)
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Queue is currently unavailable.",
        ) from exc

    return database


@router.delete("/{database_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_database(
    project_id: int,
    database_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_project(project_id, db, current_user)
    database = db.get(ManagedDatabase, database_id)

    if database is None or database.project_id != project.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Database not found",
        )

    try:
        database_service.remove_database(database.id)
    except DockerException as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not remove the database.",
        ) from exc

    db.delete(database)
    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)
