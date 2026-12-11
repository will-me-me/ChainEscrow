from datetime import datetime, timezone
from enum import Enum

from beanie import Document, Indexed, Link
from pydantic import Field

from backend.models.escrow import Escrow
from backend.models.milestone import Milestone
from backend.models.user import User


class DisputeStatus(str, Enum):
    OPEN = "open"
    RESOLVED = "resolved"
    WITHDRAWN = "withdrawn"


class DisputeResolution(str, Enum):
    RELEASE = "release_to_freelancer"
    REFUND = "refund_to_client"


class Dispute(Document):
    escrow: Link[Escrow]
    milestone: Link[Milestone]
    initiated_by: Link[User]
    reason: str
    description: str
    evidence: list[str] = Field(default_factory=list)
    status: DisputeStatus = DisputeStatus.OPEN
    resolution: DisputeResolution | None = None
    resolution_tx_hash: str | None = None
    resolved_by: Link[User] | None = None
    resolved_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "disputes"
        indexes = [
            [("escrow.$id", 1), ("milestone.$id", 1)],
            "status",
        ]