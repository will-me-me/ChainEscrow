from datetime import datetime, timezone
from enum import Enum

from beanie import Document, Indexed, Link, PydanticObjectId
from pydantic import BaseModel, Field

from backend.models.user import User


class ProjectStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Budget(BaseModel):
    amount: str  # decimal string, e.g. "1000"
    token: str = "USDC"
    token_address: str = ""


class Project(Document):
    client: Link[User]
    title: Indexed(str)
    description: str
    skills: list[str] = Field(default_factory=list)
    budget: Budget
    deadline: datetime
    status: ProjectStatus = ProjectStatus.OPEN
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "projects"
        indexes = [
            [("status", 1), ("created_at", -1)],
            "client.$id",
            "skills",
        ]