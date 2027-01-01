from pydantic import BaseModel, ConfigDict, Field


class EnvironmentVariableSet(BaseModel):
    key: str = Field(max_length=128, pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")
    value: str = Field(max_length=4096, pattern=r"^[^\x00]*$")


class EnvironmentVariableRead(BaseModel):
    """Values are never sent back to the client."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    key: str
