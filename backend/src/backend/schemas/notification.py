from datetime import datetime

from pydantic import BaseModel


class NotificationOut(BaseModel):
    id: str
    title: str
    message: str
    type: str
    reference_id: str | None
    is_read: bool
    created_at: datetime

    @classmethod
    def from_doc(cls, doc) -> "NotificationOut":
        return cls(
            id=str(doc.id),
            title=doc.title,
            message=doc.message,
            type=doc.type,
            reference_id=doc.reference_id,
            is_read=doc.is_read,
            created_at=doc.created_at,
        )