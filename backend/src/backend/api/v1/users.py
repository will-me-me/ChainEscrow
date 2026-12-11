from fastapi import APIRouter, Depends

from backend.api.v1.deps import get_current_user
from backend.models.user import User
from backend.schemas.user import UserPublic

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserPublic)
async def get_me(current: User = Depends(get_current_user)) -> UserPublic:
    return UserPublic.from_doc(current)