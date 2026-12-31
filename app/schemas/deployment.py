from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DeploymentCreate(BaseModel):
    repository_url: str = Field(max_length=2048, pattern=r"^https://")
    branch: str = Field(default="main", min_length=1, max_length=128)


class DeploymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    repository_url: str
    branch: str
    status: str
    image: str | None
    container_id: str | None
    url: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime
