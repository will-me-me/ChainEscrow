from fastapi import APIRouter, Depends

from backend.api.v1.deps import get_current_user
from backend.models.user import User
from backend.schemas.proposal import ProposalOut
from backend.services.project_service import ProposalService

router = APIRouter(prefix="/proposals", tags=["proposals"])


@router.patch("/{proposal_id}/accept", response_model=ProposalOut)
async def accept_proposal(
    proposal_id: str, current: User = Depends(get_current_user)
) -> ProposalOut:
    proposal = await ProposalService.accept(current, proposal_id)
    return ProposalOut.from_doc(proposal)