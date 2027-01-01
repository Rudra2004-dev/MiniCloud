from pathlib import Path

import docker
from docker.client import DockerClient
from docker.models.containers import Container
from docker.models.images import Image

from app.schemas.resources import ContainerResourceConfig


class DockerService:
    """Service for interacting with Docker Engine."""

    def __init__(self, client: DockerClient | None = None) -> None:
        """Initialize the Docker client."""
        self.client = client or docker.from_env()

    def check_connection(self) -> bool:
        """Check whether Docker Engine is reachable."""
        return self.client.ping()

    def list_containers(self, all: bool = True) -> list[Container]:
        """Return Docker containers."""
        return self.client.containers.list(all=all)

    def get_container(self, container_id: str) -> Container:
        """Retrieve a container by its ID or name."""
        return self.client.containers.get(container_id)

    def close(self) -> None:
        """Close the Docker client connection."""
        self.client.close()

    def build_image(
        self,
        context_path: str,
        image_tag: str,
    ) -> Image:
        """Build a Docker image from a local application directory."""

        build_path = Path(context_path).resolve()

        if not build_path.is_dir():
            raise ValueError("Build context directory does not exist.")

        dockerfile = build_path / "Dockerfile"

        if not dockerfile.is_file():
            raise ValueError("Dockerfile not found in build context.")

        if not image_tag.strip():
            raise ValueError("Image tag cannot be empty.")

        image, _ = self.client.images.build(
            path=str(build_path),
            dockerfile="Dockerfile",
            tag=image_tag,
            rm=True,
            pull=True,
        )

        return image

    def create_container(
        self,
        image_tag: str,
        container_name: str,
        resources: ContainerResourceConfig | None = None,
        labels: dict[str, str] | None = None,
        network: str | None = None,
        environment: dict[str, str] | None = None,
    ) -> Container:
        """Create a resource-limited container."""

        if not image_tag.strip():
            raise ValueError("Image tag cannot be empty.")

        if not container_name.strip():
            raise ValueError("Container name cannot be empty.")

        config = resources or ContainerResourceConfig()

        self.client.images.get(image_tag)

        options = {}

        if network:
            options["network"] = network

        if environment:
            options["environment"] = environment

        return self.client.containers.create(
            image=image_tag,
            name=container_name,
            detach=True,
            init=True,
            mem_limit=f"{config.memory_limit_mb}m",
            nano_cpus=int(config.cpu_limit * 1_000_000_000),
            pids_limit=config.pids_limit,
            read_only=True,
            cap_drop=["ALL"],
            security_opt=["no-new-privileges:true"],
            labels={"managed-by": "minicloud", **(labels or {})},
            **options,
        )

    def start_container(self, container_id: str) -> Container:
        """Start a previously created container."""

        container = self.get_container(container_id)
        container.start()
        container.reload()

        return container

    def stop_container(
        self,
        container_id: str,
        timeout: int = 10,
    ) -> Container:
        """Stop a running container gracefully."""

        container = self.get_container(container_id)
        container.stop(timeout=timeout)
        container.reload()

        return container

    def remove_container(self, container_id: str) -> None:
        """Remove a stopped container."""

        container = self.get_container(container_id)
        container.remove()

    def get_container_stats(self, container_id: str) -> dict:
        """Return current resource usage for a container."""

        container = self.get_container(container_id)

        stats = container.stats(stream=False)

        memory_stats = stats.get("memory_stats", {})
        memory_usage = memory_stats.get("usage", 0)
        memory_limit = memory_stats.get("limit", 0)

        # Exclude cache from memory usage where Docker provides it.
        cache = memory_stats.get("stats", {}).get(
            "inactive_file",
            memory_stats.get("stats", {}).get("cache", 0),
        )

        actual_memory_usage = max(memory_usage - cache, 0)

        memory_percent = (
            actual_memory_usage / memory_limit * 100 if memory_limit else 0.0
        )

        cpu_stats = stats.get("cpu_stats", {})
        previous_cpu_stats = stats.get("precpu_stats", {})

        cpu_delta = cpu_stats.get("cpu_usage", {}).get(
            "total_usage", 0
        ) - previous_cpu_stats.get("cpu_usage", {}).get("total_usage", 0)

        system_delta = cpu_stats.get("system_cpu_usage", 0) - previous_cpu_stats.get(
            "system_cpu_usage", 0
        )

        online_cpus = cpu_stats.get(
            "online_cpus",
            len(cpu_stats.get("cpu_usage", {}).get("percpu_usage", [])),
        )

        cpu_percent = (
            (cpu_delta / system_delta) * online_cpus * 100 if system_delta > 0 else 0.0
        )

        container.reload()

        return {
            "container_id": container.id,
            "name": container.name,
            "status": container.status,
            "memory_usage_mb": actual_memory_usage / (1024 * 1024),
            "memory_limit_mb": memory_limit / (1024 * 1024),
            "memory_percent": memory_percent,
            "cpu_percent": cpu_percent,
        }


# Create a reusable service instance.
docker_service = DockerService()
