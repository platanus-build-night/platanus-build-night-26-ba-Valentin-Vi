from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_db
from app.models.field_owner import FieldOwner
from app.models.player import Player
from app.models.user import User, UserType
from app.schemas.auth import LoginInput, RegisterInput, Token
from app.services.auth import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterInput, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(User.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    if body.user_type == UserType.PLAYER and body.position is None:
        raise HTTPException(status_code=422, detail="position is required for PLAYER accounts")

    user = User(
        email=body.email,
        hashed_password=hash_password(body.password),
        user_type=body.user_type,
    )
    db.add(user)
    await db.flush()  # get user.id

    if body.user_type == UserType.PLAYER:
        player = Player(user_id=user.id, name=body.name, position=body.position)
        db.add(player)
    else:
        owner = FieldOwner(user_id=user.id, name=body.name)
        db.add(owner)

    await db.commit()
    return Token(access_token=create_access_token(user.id))


@router.post("/login", response_model=Token)
async def login(body: LoginInput, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return Token(access_token=create_access_token(user.id))
