from datetime import datetime, timezone

from beanie import Document, Indexed
from pydantic import Field


class Notification(Document):
    user_id: Indexed(str)
    title: str
    message: str
    type: str
    reference_id: str | None = None
    is_read: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "notifications"
        indexes = [
            [("user_id", 1), ("is_read", 1), ("created_at", -1)],
        ]