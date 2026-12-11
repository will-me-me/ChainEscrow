from datetime import datetime, timezone
from enum import Enum

from beanie import Document, Link
from pydantic import Field

from backend.models.escrow import Escrow


class MilestoneStatus(str, Enum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    RELEASED = "released"
    DISPUTED = "disputed"


class Milestone(Document):
    escrow: Link[Escrow]
    onchain_index: int
    title: str
    description: str = ""
    amount: str  # base units
    status: MilestoneStatus = MilestoneStatus.PENDING
    submitted_at: datetime | None = None
    approved_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "milestones"
        indexes = [
            [("escrow.$id", 1), ("onchain_index", 1)],
        ]