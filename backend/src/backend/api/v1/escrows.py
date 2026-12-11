from fastapi import APIRouter, Depends

from backend.api.v1.deps import get_current_user
from backend.models.user import User
from backend.schemas.escrow import EscrowOut, FundRequest, CreateEscrowRequest
from backend.services.escrow_service import EscrowService

router = APIRouter(prefix="/escrows", tags=["escrows"])


@router.post("", response_model=EscrowOut, status_code=201)
async def create_escrow(
    payload: CreateEscrowRequest, current: User = Depends(get_current_user)
) -> EscrowOut:
    escrow = await EscrowService.create_from_proposal(current, payload.proposal_id)
    return EscrowOut.from_doc(escrow)


@router.post("/{escrow_id}/confirm-funding", response_model=EscrowOut)
async def confirm_funding(
    escrow_id: str,
    payload: FundRequest,
    current: User = Depends(get_current_user),
) -> EscrowOut:
    escrow = await EscrowService.confirm_funding(escrow_id, payload.tx_hash)
    return EscrowOut.from_doc(escrow)

from backend.schemas.milestone import MilestoneOut

@router.get("/{escrow_id}", response_model=EscrowOut)
async def get_escrow(
    escrow_id: str, current: User = Depends(get_current_user)
) -> EscrowOut:
    escrow = await EscrowService.get_or_404(escrow_id)
    return EscrowOut.from_doc(escrow)


@router.get("/{escrow_id}/milestones", response_model=list[MilestoneOut])
async def list_milestones(
    escrow_id: str, current: User = Depends(get_current_user)
) -> list[MilestoneOut]:
    ms = await EscrowService.list_milestones(escrow_id)
    return [MilestoneOut.from_doc(m) for m in ms]

from backend.schemas.escrow import EscrowParties

@router.get("/{escrow_id}/parties", response_model=EscrowParties)
async def get_escrow_parties(
    escrow_id: str, current: User = Depends(get_current_user)
) -> EscrowParties:
    data = await EscrowService.get_parties(escrow_id)
    return EscrowParties(**data)