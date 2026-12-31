from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

DOMAIN_PATTERN = r"^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$"


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )
    description: str | None = None


class ProjectDomain(BaseModel):
    domain: str | None = Field(max_length=253, pattern=DOMAIN_PATTERN)

    @field_validator("domain", mode="before")
    @classmethod
    def lowercase(cls, value):
        return value.strip().lower() if isinstance(value, str) else value


class ProjectRead(BaseModel):
    id: int
    name: str
    description: str | None
    owner_id: int
    created_at: datetime
    custom_domain: str | None
    model_config = ConfigDict(from_attributes=True)
