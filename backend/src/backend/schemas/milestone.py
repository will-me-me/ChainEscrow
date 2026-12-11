from datetime import datetime

from pydantic import BaseModel
from beanie import Link

from backend.models.milestone import MilestoneStatus


class ReleaseConfirm(BaseModel):
    tx_hash: str


class MilestoneOut(BaseModel):
    id: str
    escrow_id: str
    onchain_index: int
    title: str
    description: str
    amount: str
    status: MilestoneStatus
    submitted_at: datetime | None
    approved_at: datetime | None
    created_at: datetime

    @classmethod
    def from_doc(cls, doc) -> "MilestoneOut":
        escrow = doc.escrow
        escrow_id = escrow.ref.id if isinstance(escrow, Link) else escrow.id
        return cls(
            id=str(doc.id),
            escrow_id=str(escrow_id),
            onchain_index=doc.onchain_index,
            title=doc.title,
            description=doc.description,
            amount=doc.amount,
            status=doc.status,
            submitted_at=doc.submitted_at,
            approved_at=doc.approved_at,
            created_at=doc.created_at,
        )