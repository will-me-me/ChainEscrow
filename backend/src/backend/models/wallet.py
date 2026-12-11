from datetime import datetime, timezone

from beanie import Document, Indexed, Link, PydanticObjectId
from pydantic import Field

from backend.models.user import User


class Wallet(Document):
    user: Link[User]
    address: Indexed(str)  # lowercase hex
    chain_id: int = 84532
    wallet_provider: str = "metamask"
    is_primary: bool = True
    is_verified: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "wallets"
        indexes = [
            [("user.$id", 1), ("address", 1), ("chain_id", 1)],
        ]