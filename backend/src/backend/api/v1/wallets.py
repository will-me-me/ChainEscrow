from fastapi import APIRouter, Depends, Request

from backend.api.v1.deps import get_current_user
from backend.models.user import User
from backend.schemas.wallet import (
    NonceRequest,
    NonceResponse,
    VerifyRequest,
    WalletPublic,
)
from backend.core.limiter import limiter
from backend.services.wallet_service import NONCE_TTL, WalletService

router = APIRouter(prefix="/wallets", tags=["wallets"])


@router.post("/nonce", response_model=NonceResponse)
@limiter.limit("10/minute")
async def request_nonce(request: Request, payload: NonceRequest) -> NonceResponse:
    nonce = await WalletService.generate_nonce(payload.address)
    return NonceResponse(nonce=nonce, expires_in=NONCE_TTL)


@router.post("/verify", response_model=WalletPublic, status_code=201)
async def verify_wallet(
    payload: VerifyRequest, current: User = Depends(get_current_user)
) -> WalletPublic:
    wallet = await WalletService.verify_and_link(
        current, payload.address, payload.signature
    )
    return WalletPublic.from_doc(wallet)