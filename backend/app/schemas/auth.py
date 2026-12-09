"""Authentication and user schemas."""

from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    """Registration payload for a new user."""

    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="creator", pattern="^(creator|admin)$")


class UserLogin(BaseModel):
    """Login credentials payload."""

    email: EmailStr
    password: str = Field(..., min_length=1)


class UserResponse(BaseModel):
    """Public user profile representation."""

    id: str
    email: str
    full_name: str
    role: str
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT access token and user metadata."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
