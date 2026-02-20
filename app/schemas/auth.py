from pydantic import BaseModel, EmailStr

from app.models.user import UserType
from app.models.player import Position


class RegisterInput(BaseModel):
    email: EmailStr
    password: str
    user_type: UserType
    name: str
    position: Position | None = None  # required only for PLAYER


class LoginInput(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
