from fastapi import APIRouter, Depends

from backend.api.v1.deps import get_current_user
from backend.models.user import User
from backend.schemas.milestone import MilestoneOut, ReleaseConfirm
from backend.services.milestone_service import MilestoneService

router = APIRouter(prefix="/milestones", tags=["milestones"])


@router.post("/{milestone_id}/submit", response_model=MilestoneOut)
async def submit_milestone(
    milestone_id: str, current: User = Depends(get_current_user)
) -> MilestoneOut:
    m = await MilestoneService.submit(current, milestone_id)
    return MilestoneOut.from_doc(m)


@router.post("/{milestone_id}/approve", response_model=MilestoneOut)
async def approve_milestone(
    milestone_id: str, current: User = Depends(get_current_user)
) -> MilestoneOut:
    m = await MilestoneService.approve(current, milestone_id)
    return MilestoneOut.from_doc(m)


@router.post("/{milestone_id}/confirm-release", response_model=MilestoneOut)
async def confirm_release(
    milestone_id: str, payload: ReleaseConfirm
) -> MilestoneOut:
    m = await MilestoneService.confirm_release(milestone_id, payload.tx_hash)
    return MilestoneOut.from_doc(m)