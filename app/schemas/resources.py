from pydantic import BaseModel, Field


class ContainerResourceConfig(BaseModel):
    memory_limit_mb: int = Field(default=256, ge=64, le=2048)
    cpu_limit: float = Field(default=0.5, gt=0, le=2.0)
    pids_limit: int = Field(default=100, ge=20, le=500)


class ContainerResourceUsage(BaseModel):
    container_id: str
    name: str
    status: str
    memory_usage_mb: float
    memory_limit_mb: float
    memory_percent: float
    cpu_percent: float
