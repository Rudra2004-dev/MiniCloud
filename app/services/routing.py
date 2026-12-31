import re

from docker.models.images import Image

from app.core.config import settings

DEFAULT_APP_PORT = 8000


def detect_port(image: Image) -> int:
    """Use the lowest TCP port the Dockerfile EXPOSEs, or 8000."""
    exposed = (image.attrs.get("Config") or {}).get("ExposedPorts") or {}
    ports = [int(key.split("/")[0]) for key in exposed if key.endswith("/tcp")]
    return min(ports, default=DEFAULT_APP_PORT)


def _base_host() -> str:
    return settings.APP_BASE_DOMAIN.split(":")[0]


def is_reserved_domain(domain: str) -> bool:
    """Stop users claiming another deployment's automatic subdomain."""
    base = re.escape(_base_host())
    return domain == _base_host() or bool(re.fullmatch(rf"app-\d+\.{base}", domain))


def public_url(deployment_id: int) -> str:
    scheme = "https" if settings.APP_HTTPS else "http"
    return f"{scheme}://app-{deployment_id}.{settings.APP_BASE_DOMAIN}"


def traefik_labels(
    deployment_id: int,
    port: int,
    custom_domain: str | None = None,
) -> dict[str, str]:
    name = f"minicloud-{deployment_id}"
    hosts = {name: f"app-{deployment_id}.{_base_host()}"}

    if custom_domain:
        hosts[f"{name}-custom"] = custom_domain

    labels = {
        "traefik.enable": "true",
        "traefik.docker.network": settings.APP_NETWORK,
        f"traefik.http.services.{name}.loadbalancer.server.port": str(port),
    }

    # One router per host, so a broken custom domain cannot block the other.
    for router, host in hosts.items():
        prefix = f"traefik.http.routers.{router}"
        labels[f"{prefix}.rule"] = f"Host(`{host}`)"
        labels[f"{prefix}.service"] = name
        labels[f"{prefix}.entrypoints"] = "web"

        if settings.APP_HTTPS:
            labels[f"{prefix}.entrypoints"] = "websecure"
            labels[f"{prefix}.tls.certresolver"] = "letsencrypt"

    return labels
