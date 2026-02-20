from pydantic import BaseModel


class FieldCreate(BaseModel):
    name: str
    description: str | None = None
    address: str | None = None
    latitude: float
    longitude: float


class FieldUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    is_active: bool | None = None


class FieldOut(BaseModel):
    id: int
    owner_id: int
    name: str
    description: str | None
    address: str | None
    latitude: float
    longitude: float
    is_active: bool

    model_config = {"from_attributes": True}
