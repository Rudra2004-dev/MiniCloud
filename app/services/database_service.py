import time

from docker.errors import ImageNotFound, NotFound

from app.services.docker_service import docker_service

POSTGRES_IMAGE = "postgres:16-alpine"
READY_ATTEMPTS = 60
READY_WAIT_SECONDS = 1


def container_name(database_id: int) -> str:
    return f"minicloud-db-{database_id}"


def volume_name(database_id: int) -> str:
    return f"minicloud-db-{database_id}-data"


def network_name(project_id: int) -> str:
    return f"minicloud-project-{project_id}"


def _ensure_network(project_id: int) -> str:
    client = docker_service.client
    name = network_name(project_id)

    try:
        client.networks.get(name)
    except NotFound:
        # Internal: containers on this network get no route to the outside.
        client.networks.create(name, driver="bridge", internal=True)

    return name


def _ensure_image(image: str) -> None:
    client = docker_service.client

    try:
        client.images.get(image)
    except ImageNotFound:
        client.images.pull(image)


def remove_container(database_id: int) -> None:
    try:
        docker_service.get_container(container_name(database_id)).remove(force=True)
    except NotFound:
        pass


def remove_database(database_id: int) -> None:
    """Delete the container and its data. This cannot be undone."""
    remove_container(database_id)

    try:
        docker_service.client.volumes.get(volume_name(database_id)).remove()
    except NotFound:
        pass


def remove_network(project_id: int) -> None:
    try:
        docker_service.client.networks.get(network_name(project_id)).remove()
    except NotFound:
        pass


def _wait_until_ready(container) -> None:
    # Checking over TCP skips the temporary server Postgres runs during setup.
    command = ["pg_isready", "-h", "127.0.0.1", "-U", "app", "-d", "app"]

    for _ in range(READY_ATTEMPTS):
        container.reload()

        if container.status == "exited":
            break
        if container.exec_run(command).exit_code == 0:
            return

        time.sleep(READY_WAIT_SECONDS)

    output = container.logs(tail=20).decode("utf-8", errors="replace")
    raise RuntimeError(f"PostgreSQL did not become ready:\n{output}")


def start_postgres(database_id: int, project_id: int, password: str) -> None:
    client = docker_service.client

    _ensure_image(POSTGRES_IMAGE)
    network = _ensure_network(project_id)
    client.volumes.create(name=volume_name(database_id))
    remove_container(database_id)

    container = client.containers.create(
        image=POSTGRES_IMAGE,
        name=container_name(database_id),
        detach=True,
        environment={
            "POSTGRES_USER": "app",
            "POSTGRES_PASSWORD": password,
            "POSTGRES_DB": "app",
        },
        volumes={
            volume_name(database_id): {
                "bind": "/var/lib/postgresql/data",
                "mode": "rw",
            }
        },
        network=network,
        mem_limit="512m",
        pids_limit=200,
        security_opt=["no-new-privileges:true"],
        restart_policy={"Name": "unless-stopped"},
        labels={"managed-by": "minicloud"},
    )
    container.start()
    _wait_until_ready(container)
