from fastapi import FastAPI

from app.api.health import router
from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    description="Self-hosted cloud application platform.",
    version="0.1.0",
)

app.include_router(router)


@app.get("/")
def root():
    return {
        "message": "Welcome to MiniCloud",
        "version": "0.1.0",
    }
