from beanie import PydanticObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Query

from backend.api.v1.deps import get_current_user
from backend.models.notification import Notification
from backend.models.user import User
from backend.schemas.notification import NotificationOut

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationOut])
async def list_notifications(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    unread_only: bool = Query(False),
    current: User = Depends(get_current_user),
) -> list[NotificationOut]:
    query = Notification.find(Notification.user_id == str(current.id))
    if unread_only:
        query = query.find(Notification.is_read == False)
    docs = await query.sort(-Notification.created_at).skip(skip).limit(limit).to_list()
    return [NotificationOut.from_doc(d) for d in docs]


@router.patch("/{notification_id}/read", response_model=NotificationOut)
async def mark_read(
    notification_id: str, current: User = Depends(get_current_user)
) -> NotificationOut:
    try:
        oid = PydanticObjectId(notification_id)
    except (InvalidId, TypeError):
        raise HTTPException(404, "Notification not found")

    notif = await Notification.get(oid)
    if not notif or notif.user_id != str(current.id):
        raise HTTPException(404, "Notification not found")

    notif.is_read = True
    await notif.save()
    return NotificationOut.from_doc(notif)


@router.patch("/read-all", response_model=dict)
async def mark_all_read(current: User = Depends(get_current_user)) -> dict:
    result = await Notification.find(
        Notification.user_id == str(current.id),
        Notification.is_read == False,
    ).update({"$set": {"is_read": True}})
    return {"updated": result.modified_count if result else 0}