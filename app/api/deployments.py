import asyncio
import json

from docker.errors import DockerException, NotFound
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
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
from app.services.docker_service import docker_service

LOG_LINES = 200
LOG_POLL_SECONDS = 1
# The browser reconnects after this, which also re-checks the login.
LOG_MAX_POLLS = 600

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


def _get_owned_deployment(
    project_id: int, deployment_id: int, db: Session, user: User
) -> Deployment:
    project = _get_owned_project(project_id, db, user)
    deployment = db.get(Deployment, deployment_id)

    if deployment is None or deployment.project_id != project.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deployment not found",
        )

    return deployment


def _queue_deployment(
    db: Session, project_id: int, repository_url: str, branch: str
) -> Deployment:
    deployment = Deployment(
        project_id=project_id,
        repository_url=repository_url,
        branch=branch,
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

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Deployment queue is currently unavailable.",
        ) from exc

    return deployment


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

    return _queue_deployment(
        db, project.id, deployment_data.repository_url, deployment_data.branch
    )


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
    return _get_owned_deployment(project_id, deployment_id, db, current_user)


@router.post(
    "/{deployment_id}/redeploy",
    response_model=DeploymentRead,
    status_code=status.HTTP_201_CREATED,
)
def redeploy(
    project_id: int,
    deployment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    old = _get_owned_deployment(project_id, deployment_id, db, current_user)

    return _queue_deployment(db, old.project_id, old.repository_url, old.branch)


@router.post("/{deployment_id}/stop", response_model=DeploymentRead)
def stop_deployment(
    project_id: int,
    deployment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deployment = _get_owned_deployment(project_id, deployment_id, db, current_user)

    if deployment.status != "running":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only a running deployment can be stopped.",
        )

    try:
        container = docker_service.get_container(
            f"minicloud-deployment-{deployment.id}"
        )
        container.remove(force=True)
    except NotFound:
        pass
    except DockerException as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not stop the container.",
        ) from exc

    deployment.status = "stopped"
    deployment.url = None
    db.commit()
    db.refresh(deployment)

    return deployment


async def _log_events(container, request: Request):
    previous = None

    for _ in range(LOG_MAX_POLLS):
        if await request.is_disconnected():
            return

        try:
            await run_in_threadpool(container.reload)
            output = await run_in_threadpool(container.logs, tail=LOG_LINES)
        except DockerException:
            break

        text = output.decode("utf-8", errors="replace")

        # A comment line keeps the connection open while the app is quiet.
        yield f"data: {json.dumps(text)}\n\n" if text != previous else ": ping\n\n"
        previous = text

        if container.status != "running":
            break

        await asyncio.sleep(LOG_POLL_SECONDS)
    else:
        return

    yield "event: end\ndata: end\n\n"


@router.get("/{deployment_id}/logs")
def stream_logs(
    project_id: int,
    deployment_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deployment = _get_owned_deployment(project_id, deployment_id, db, current_user)
    name = f"minicloud-deployment-{deployment.id}"

    # Release the database connection before the long-running response starts.
    db.close()

    try:
        container = docker_service.get_container(name)
    except NotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This deployment has no container.",
        ) from exc
    except DockerException as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Docker Engine is unavailable.",
        ) from exc

    return StreamingResponse(
        _log_events(container, request),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"},
    )
