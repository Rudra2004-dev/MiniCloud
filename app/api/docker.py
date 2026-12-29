from docker.errors import DockerException, NotFound
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies.auth import get_current_user
from app.schemas.docker import ContainerRead, DockerStatusResponse
from app.schemas.resources import ContainerResourceUsage
from app.services.docker_service import docker_service

router = APIRouter(
    prefix="/api/v1/docker",
    tags=["Docker"],
    dependencies=[Depends(get_current_user)],
)


def _build_container_response(container) -> ContainerRead:
    """Build a container response without inspecting its image separately."""
    attrs = container.attrs

    image = (attrs.get("Config") or {}).get("Image") or attrs.get("Image") or "unknown"

    return ContainerRead(
        id=container.id,
        name=container.name,
        status=container.status,
        image=image,
    )


@router.get("/status", response_model=DockerStatusResponse)
def get_docker_status() -> DockerStatusResponse:
    """Check Docker Engine connectivity."""
    try:
        connected = docker_service.check_connection()
        return DockerStatusResponse(
            connected=connected,
            message="Docker Engine is connected.",
        )
    except DockerException as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Docker Engine is unavailable.",
        ) from exc


@router.get("/containers", response_model=list[ContainerRead])
def list_containers() -> list[ContainerRead]:
    """List all Docker containers."""
    try:
        containers = docker_service.list_containers(all=True)

        return [_build_container_response(container) for container in containers]
    except DockerException as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to retrieve Docker containers.",
        ) from exc


@router.get(
    "/containers/{container_id}",
    response_model=ContainerRead,
)
def get_container(container_id: str) -> ContainerRead:
    """Retrieve a Docker container."""
    try:
        container = docker_service.get_container(container_id)
        return _build_container_response(container)

    except NotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Container not found.",
        ) from exc

    except DockerException as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to retrieve Docker container.",
        ) from exc


@router.get(
    "/containers/{container_id}/stats",
    response_model=ContainerResourceUsage,
)
def get_container_stats(container_id: str) -> ContainerResourceUsage:
    """Get container resource usage."""

    try:
        stats = docker_service.get_container_stats(container_id)
        return ContainerResourceUsage(**stats)

    except NotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Container not found.",
        ) from exc

    except DockerException as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to retrieve container statistics.",
        ) from exc
