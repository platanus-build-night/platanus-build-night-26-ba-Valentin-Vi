import json

from pydantic import BaseModel, field_validator


class FieldCreate(BaseModel):
    name: str
    description: str | None = None
    address: str | None = None
    latitude: float
    longitude: float
    min_age: int | None = None
    max_age: int | None = None
    min_elo: float | None = None
    max_elo: float | None = None
    price_per_match: float | None = None
    available_formats: list[str] | None = None


class FieldUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    is_active: bool | None = None
    min_age: int | None = None
    max_age: int | None = None
    min_elo: float | None = None
    max_elo: float | None = None
    price_per_match: float | None = None
    available_formats: list[str] | None = None


class FieldOut(BaseModel):
    id: int
    owner_id: int
    name: str
    description: str | None
    address: str | None
    latitude: float
    longitude: float
    is_active: bool
    min_age: int | None
    max_age: int | None
    min_elo: float | None
    max_elo: float | None
    price_per_match: float | None
    available_formats: list[str] | None

    model_config = {"from_attributes": True}

    @field_validator("available_formats", mode="before")
    @classmethod
    def parse_formats(cls, v: object) -> list[str] | None:
        if isinstance(v, str):
            return json.loads(v)
        return v  # type: ignore[return-value]
