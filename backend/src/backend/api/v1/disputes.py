from fastapi import APIRouter, Depends, Query

from backend.api.v1.deps import get_current_user, require_arbitrator
from backend.models.user import User
from backend.schemas.dispute import (
    DisputeCreate,
    DisputeOut,
    DisputeResolve,
    EvidenceAdd,
)
from backend.services.dispute_service import DisputeService

router = APIRouter(prefix="/disputes", tags=["disputes"])


@router.post("", response_model=DisputeOut, status_code=201)
async def open_dispute(
    payload: DisputeCreate, current: User = Depends(get_current_user)
) -> DisputeOut:
    dispute = await DisputeService.open(current, payload)
    return DisputeOut.from_doc(dispute)


@router.get("", response_model=list[DisputeOut])
async def list_disputes(
    status: str | None = Query(None),
    current: User = Depends(get_current_user),
) -> list[DisputeOut]:
    from backend.models.dispute import Dispute
    q = Dispute.find()
    if status:
        q = q.find(Dispute.status == status)
    docs = await q.sort(-Dispute.created_at).to_list()
    return [DisputeOut.from_doc(d) for d in docs]


@router.get("/{dispute_id}", response_model=DisputeOut)
async def get_dispute(
    dispute_id: str, current: User = Depends(get_current_user)
) -> DisputeOut:
    dispute = await DisputeService._get_or_404(dispute_id)
    return DisputeOut.from_doc(dispute)


@router.post("/{dispute_id}/evidence", response_model=DisputeOut)
async def add_evidence(
    dispute_id: str,
    payload: EvidenceAdd,
    current: User = Depends(get_current_user),
) -> DisputeOut:
    dispute = await DisputeService.add_evidence(current, dispute_id, payload)
    return DisputeOut.from_doc(dispute)


@router.post("/{dispute_id}/resolve", response_model=DisputeOut)
async def resolve_dispute(
    dispute_id: str,
    payload: DisputeResolve,
    arbitrator: User = Depends(require_arbitrator),
) -> DisputeOut:
    dispute = await DisputeService.resolve(arbitrator, dispute_id, payload)
    return DisputeOut.from_doc(dispute)