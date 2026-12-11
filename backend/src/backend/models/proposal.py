from datetime import datetime, timezone
from enum import Enum

from beanie import Document, Indexed, Link
from pydantic import Field

from backend.models.project import Project
from backend.models.user import User


class ProposalStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class Proposal(Document):
    project: Link[Project]
    freelancer: Link[User]
    cover_letter: str
    proposed_amount: str
    estimated_days: int
    status: ProposalStatus = ProposalStatus.PENDING
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "proposals"
        indexes = [
            [("project.$id", 1), ("freelancer.$id", 1)],
            "status",
        ]