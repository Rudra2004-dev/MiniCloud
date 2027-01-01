from cryptography.fernet import Fernet

from app.core.config import settings


def _fernet() -> Fernet:
    if not settings.ENV_ENCRYPTION_KEY:
        raise RuntimeError("ENV_ENCRYPTION_KEY is not set.")

    return Fernet(settings.ENV_ENCRYPTION_KEY)


def encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    return _fernet().decrypt(value.encode()).decode()
