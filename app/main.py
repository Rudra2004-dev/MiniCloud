from fastapi import FastAPI

from app.api import (
    auth,
    databases,
    deployments,
    docker,
    environment,
    health,
    projects,
)

app = FastAPI(
    title="MiniCloud",
    version="0.2.0",
)


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(docker.router)
app.include_router(deployments.router)
app.include_router(environment.router)
app.include_router(databases.router)


@app.get("/")
def root():
    return {
        "message": "Welcome to MiniCloud",
        "version": "0.2.0",
    }
