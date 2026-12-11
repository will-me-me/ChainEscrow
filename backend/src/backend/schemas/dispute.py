from datetime import datetime

from pydantic import BaseModel, Field

from beanie import Link
from backend.models.dispute import DisputeResolution, DisputeStatus


class DisputeCreate(BaseModel):
    escrow_id: str
    milestone_id: str
    reason: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=20, max_length=4000)
    tx_hash: str  # openDispute() transaction hash


class EvidenceAdd(BaseModel):
    url: str = Field(min_length=8)


class DisputeResolve(BaseModel):
    resolution: DisputeResolution
    tx_hash: str
    notes: str | None = None


class DisputeOut(BaseModel):
    id: str
    escrow_id: str
    milestone_id: str
    initiated_by: str
    reason: str
    description: str
    evidence: list[str]
    status: DisputeStatus
    resolution: DisputeResolution | None
    resolution_tx_hash: str | None
    resolved_at: datetime | None
    created_at: datetime

    @classmethod
    def from_doc(cls, doc) -> "DisputeOut":
        escrow = doc.escrow
        escrow_id = escrow.ref.id if isinstance(escrow, Link) else escrow.id
        return cls(
            id=str(doc.id),
            escrow_id=str(escrow_id),
            milestone_id=str(doc.milestone.ref.id),
            initiated_by=str(doc.initiated_by.ref.id),
            reason=doc.reason,
            description=doc.description,
            evidence=doc.evidence,
            status=doc.status,
            resolution=doc.resolution,
            resolution_tx_hash=doc.resolution_tx_hash,
            resolved_at=doc.resolved_at,
            created_at=doc.created_at,
        )