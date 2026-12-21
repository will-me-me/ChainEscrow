from fastapi import APIRouter, Request

from backend.schemas.auth import LoginRequest, RefreshRequest, RegisterRequest, TokenPair
from backend.schemas.user import UserPublic
from backend.services.auth_service import AuthService
from backend.core.limiter import limiter

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserPublic, status_code=201)
@limiter.limit("3/minute")
async def register(request: Request, payload: RegisterRequest) -> UserPublic:
    user = await AuthService.register(payload)
    return UserPublic.from_doc(user)


@router.post("/login", response_model=TokenPair)
@limiter.limit("5/minute")
async def login(request: Request, payload: LoginRequest) -> TokenPair:
    access, refresh = await AuthService.login(payload)
    return TokenPair(access_token=access, refresh_token=refresh)


@router.post("/refresh", response_model=TokenPair)
async def refresh(payload: RefreshRequest) -> TokenPair:
    access, refresh_token = await AuthService.refresh(payload.refresh_token)
    return TokenPair(access_token=access, refresh_token=refresh_token)