from datetime import datetime, timezone
from enum import Enum

from beanie import Document, Indexed
from pydantic import EmailStr, Field


class UserRole(str, Enum):
    CLIENT = "client"
    FREELANCER = "freelancer"
    ARBITRATOR = "arbitrator"
    ADMIN = "admin"


class User(Document):
    full_name: str
    email: Indexed(EmailStr, unique=True)
    password_hash: str
    role: UserRole = UserRole.CLIENT
    bio: str | None = None
    skills: list[str] = Field(default_factory=list)
    profile_image: str | None = None
    is_verified: bool = False
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "users"