from datetime import datetime

from pydantic import BaseModel, EmailStr

from backend.models.user import UserRole


class UserPublic(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    role: UserRole
    bio: str | None = None
    skills: list[str] = []
    profile_image: str | None = None
    is_verified: bool
    created_at: datetime

    @classmethod
    def from_doc(cls, doc) -> "UserPublic":
        return cls(
            id=str(doc.id),
            full_name=doc.full_name,
            email=doc.email,
            role=doc.role,
            bio=doc.bio,
            skills=doc.skills,
            profile_image=doc.profile_image,
            is_verified=doc.is_verified,
            created_at=doc.created_at,
        )