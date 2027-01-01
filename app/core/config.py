from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "MiniCloud"
    APP_ENV: str = "development"

    DATABASE_URL: str

    # Redis configuration
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_QUEUE_NAME: str = "deployments"
    DEPLOYMENT_JOB_TIMEOUT_SECONDS: int = 900

    # Routing
    APP_BASE_DOMAIN: str = "localhost:8088"
    APP_NETWORK: str = "minicloud-apps"
    APP_HTTPS: bool = False

    # Encrypts environment variables. Generate one with Fernet.generate_key().
    ENV_ENCRYPTION_KEY: str = ""

    SECRET_KEY: str = "development-only-change-this-secret"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
