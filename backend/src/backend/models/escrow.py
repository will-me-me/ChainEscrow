from datetime import datetime, timezone
from enum import Enum

from beanie import Document, Indexed, Link
from pydantic import Field

from backend.models.project import Project
from backend.models.user import User


class EscrowStatus(str, Enum):
    CREATED = "created"
    FUNDED = "funded"
    ACTIVE = "active"
    COMPLETED = "completed"
    DISPUTED = "disputed"
    REFUNDED = "refunded"


class Escrow(Document):
    project: Link[Project]
    client: Link[User]
    freelancer: Link[User]
    contract_address: str
    chain_id: int = 84532
    onchain_escrow_id: int  # uint256 from contract
    total_amount: str  # base units string
    token_address: str
    status: EscrowStatus = EscrowStatus.CREATED
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "escrows"
        indexes = [
            [("contract_address", 1), ("onchain_escrow_id", 1), ("chain_id", 1)],
            "project.$id",
        ]