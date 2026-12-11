from fastapi import HTTPException, status

from backend.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from backend.models.user import User, UserRole
from backend.schemas.auth import LoginRequest, RegisterRequest


class AuthService:
    @staticmethod
    async def register(payload: RegisterRequest) -> User:
        existing = await User.find_one(User.email == payload.email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered",
            )
        user = User(
            full_name=payload.full_name,
            email=payload.email,
            password_hash=hash_password(payload.password),
            role=payload.role,
        )
        await user.insert()
        return user

    @staticmethod
    async def login(payload: LoginRequest) -> tuple[str, str]:
        user = await User.find_one(User.email == payload.email)
        if not user or not verify_password(payload.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled"
            )
        return create_access_token(str(user.id)), create_refresh_token(str(user.id))

    @staticmethod
    async def refresh(refresh_token: str) -> tuple[str, str]:
        try:
            payload = decode_token(refresh_token)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token"
            )
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Wrong token type"
            )
        user = await User.get(payload["sub"])
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found"
            )
        return create_access_token(str(user.id)), create_refresh_token(str(user.id))