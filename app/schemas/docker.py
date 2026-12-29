from pydantic import BaseModel, ConfigDict


class DockerStatusResponse(BaseModel):
    connected: bool
    message: str


class ContainerRead(BaseModel):
    id: str
    name: str
    status: str
    image: str

    model_config = ConfigDict(from_attributes=True)
