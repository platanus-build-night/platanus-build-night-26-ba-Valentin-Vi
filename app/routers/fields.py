import json

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_field_owner, get_db
from app.models.field import Field
from app.models.field_owner import FieldOwner
from app.schemas.field import FieldCreate, FieldOut, FieldUpdate
from app.services.geo import bounding_box, haversine

router = APIRouter(prefix="/fields", tags=["fields"])


def _serialize_formats(data: dict) -> dict:
    """Convert available_formats list → JSON string for DB storage."""
    if "available_formats" in data and isinstance(data["available_formats"], list):
        data["available_formats"] = json.dumps(data["available_formats"])
    return data


@router.post("/", response_model=FieldOut, status_code=status.HTTP_201_CREATED)
async def create_field(
    body: FieldCreate,
    owner: FieldOwner = Depends(get_current_field_owner),
    db: AsyncSession = Depends(get_db),
):
    data = _serialize_formats(body.model_dump())
    field = Field(owner_id=owner.id, **data)
    db.add(field)
    await db.commit()
    await db.refresh(field)
    return field


@router.get("/", response_model=list[FieldOut])
async def browse_fields(
    lat: float | None = Query(None),
    lng: float | None = Query(None),
    radius_km: float = Query(10.0),
    db: AsyncSession = Depends(get_db),
):
    query = select(Field).where(Field.is_active == True)  # noqa: E712

    if lat is not None and lng is not None:
        min_lat, max_lat, min_lng, max_lng = bounding_box(lat, lng, radius_km)
        query = query.where(
            Field.latitude >= min_lat,
            Field.latitude <= max_lat,
            Field.longitude >= min_lng,
            Field.longitude <= max_lng,
        )

    result = await db.execute(query)
    fields = result.scalars().all()

    if lat is not None and lng is not None:
        fields = [f for f in fields if haversine(lat, lng, f.latitude, f.longitude) <= radius_km]

    return fields


@router.get("/{field_id}", response_model=FieldOut)
async def get_field(field_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Field).where(Field.id == field_id))
    field = result.scalar_one_or_none()
    if field is None:
        raise HTTPException(status_code=404, detail="Field not found")
    return field


@router.put("/{field_id}", response_model=FieldOut)
async def update_field(
    field_id: int,
    body: FieldUpdate,
    owner: FieldOwner = Depends(get_current_field_owner),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Field).where(Field.id == field_id))
    field = result.scalar_one_or_none()
    if field is None:
        raise HTTPException(status_code=404, detail="Field not found")
    if field.owner_id != owner.id:
        raise HTTPException(status_code=403, detail="Not your field")

    data = _serialize_formats(body.model_dump(exclude_unset=True))
    for key, value in data.items():
        setattr(field, key, value)

    await db.commit()
    await db.refresh(field)
    return field
