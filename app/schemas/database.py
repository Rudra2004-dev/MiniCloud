from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class DatabaseCreate(BaseModel):
    engine: Literal["postgres"] = "postgres"


class DatabaseRead(BaseModel):
    """The password is never sent to the client."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    engine: str
    status: str
    host: str
    error_message: str | None
    created_at: datetime
