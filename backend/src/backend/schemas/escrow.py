from datetime import datetime

from pydantic import BaseModel, Field
from beanie import Link
from backend.models.escrow import EscrowStatus


class EscrowParties(BaseModel):
    client_wallet: str
    freelancer_wallet: str
    arbitrator_wallet: str

class MilestoneInput(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    amount: str  # base units string

    
class CreateEscrowRequest(BaseModel):
    proposal_id: str
    milestones: list[MilestoneInput] | None = None


class FundRequest(BaseModel):
    tx_hash: str


class EscrowOut(BaseModel):
    id: str
    project_id: str
    client_id: str
    freelancer_id: str
    contract_address: str
    chain_id: int
    onchain_escrow_id: int
    total_amount: str
    token_address: str
    status: EscrowStatus
    created_at: datetime

    @classmethod
    def from_doc(cls, doc) -> "EscrowOut":
        project = doc.project
        project_id = project.ref.id if isinstance(project, Link) else project.id
        return cls(
            id=str(doc.id),
            project_id=str(project_id),
            client_id=str(doc.client.ref.id),
            freelancer_id=str(doc.freelancer.ref.id),
            contract_address=doc.contract_address,
            chain_id=doc.chain_id,
            onchain_escrow_id=doc.onchain_escrow_id,
            total_amount=doc.total_amount,
            token_address=doc.token_address,
            status=doc.status,
            created_at=doc.created_at,
        )