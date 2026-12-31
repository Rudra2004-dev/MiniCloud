from fastapi import APIRouter, Depends, HTTPException, status
from redis.exceptions import RedisError
from rq import Retry
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.queue import deployment_queue
from app.db.session import get_db
from app.models.deployment import Deployment
from app.models.project import Project
from app.models.user import User
from app.schemas.deployment import DeploymentCreate, DeploymentRead

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/deployments",
    tags=["Deployments"],
)


def _get_owned_project(project_id: int, db: Session, user: User) -> Project:
    project = db.get(Project, project_id)

    if project is None or project.owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    return project


@router.post(
    "",
    response_model=DeploymentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_deployment(
    project_id: int,
    deployment_data: DeploymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned_project(project_id, db, current_user)

    deployment = Deployment(
        project_id=project.id,
        repository_url=deployment_data.repository_url,
        branch=deployment_data.branch,
        status="queued",
    )

    db.add(deployment)
    db.commit()
    db.refresh(deployment)

    try:
        deployment_queue.enqueue(
            "app.workers.deployment_worker.process_deployment",
            deployment.id,
            retry=Retry(max=3, interval=[10, 30, 60]),
        )
    except RedisError as exc:
        deployment.status = "failed"
        deployment.error_message = "Failed to enqueue deployment job."
        db.commit()
        db.refresh(deployment)

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Deployment queue is currently unavailable.",
        ) from exc

    return deployment


@router.get("", response_model=list[DeploymentRead])
def list_deployments(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned_project(project_id, db, current_user)

    return db.scalars(
        select(Deployment)
        .where(Deployment.project_id == project.id)
        .order_by(Deployment.id.desc())
    ).all()


@router.get("/{deployment_id}", response_model=DeploymentRead)
def get_deployment(
    project_id: int,
    deployment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned_project(project_id, db, current_user)
    deployment = db.get(Deployment, deployment_id)

    if deployment is None or deployment.project_id != project.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deployment not found",
        )

    return deployment
