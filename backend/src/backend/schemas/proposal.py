from datetime import datetime

from pydantic import BaseModel, Field
from beanie import Link
from backend.models.proposal import ProposalStatus

class ProposalCreate(BaseModel):
    cover_letter: str = Field(min_length=30)
    proposed_amount: str
    estimated_days: int = Field(gt=0, le=365)


class ProposalOut(BaseModel):
    id: str
    project_id: str
    freelancer_id: str
    cover_letter: str
    proposed_amount: str
    estimated_days: int
    status: ProposalStatus
    created_at: datetime

    @classmethod
    def from_doc(cls, doc) -> "ProposalOut":
        project = doc.project
        project_id = project.ref.id if isinstance(project, Link) else project.id
        return cls(
            id=str(doc.id),
            project_id=str(project_id),
            freelancer_id=str(doc.freelancer.ref.id),
            cover_letter=doc.cover_letter,
            proposed_amount=doc.proposed_amount,
            estimated_days=doc.estimated_days,
            status=doc.status,
            created_at=doc.created_at,
        )