from fastapi import APIRouter, Depends

from backend.api.v1.deps import require_arbitrator
from backend.models.user import User
from backend.services.reconciliation_service import ReconciliationService

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/reconciliation")
async def verify_all(
    current: User = Depends(require_arbitrator),
) -> dict:
    return await ReconciliationService.verify_all()


@router.get("/reconciliation/{escrow_id}")
async def verify_one(
    escrow_id: str,
    current: User = Depends(require_arbitrator),
) -> dict:
    return await ReconciliationService.verify_escrow(escrow_id)


@router.post("/reconciliation/{escrow_id}/fix")
async def fix_one(
    escrow_id: str,
    current: User = Depends(require_arbitrator),
) -> dict:
    return await ReconciliationService.reconcile_escrow(escrow_id)