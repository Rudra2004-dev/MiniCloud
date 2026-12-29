from docker.errors import DockerException, NotFound

from app.services.docker_service import docker_service

IMAGE_TAG = "minicloud/hello-python:dev"
CONTAINER_NAME = "minicloud-hello-test"


def main() -> None:
    try:
        # Clean up an earlier test container, if present.
        try:
            existing = docker_service.get_container(CONTAINER_NAME)
            existing.remove(force=True)
        except NotFound:
            pass

        # 1. Create
        container = docker_service.create_container(
            image_tag=IMAGE_TAG,
            container_name=CONTAINER_NAME,
        )
        print("Created:", container.id)

        # 2. Start
        container = docker_service.start_container(container.id)
        print("Started:", container.status)

        # 3. Inspect
        container = docker_service.get_container(container.id)
        print("Current status:", container.status)

        # 4. Read logs
        print("Logs:")
        print(container.logs().decode("utf-8"))

        # 5. Stop if still running
        if container.status == "running":
            container = docker_service.stop_container(container.id)
            print("Stopped:", container.status)

        # 6. Remove
        docker_service.remove_container(container.id)
        print("Removed successfully.")

    except DockerException as exc:
        print("Docker error:", exc)

    finally:
        docker_service.close()


if __name__ == "__main__":
    main()
