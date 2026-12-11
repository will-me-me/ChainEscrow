from datetime import datetime, timezone
from enum import Enum

from beanie import Document, Indexed, Link
from pydantic import Field

from backend.models.escrow import Escrow


class TxType(str, Enum):
    FUNDING = "funding"
    RELEASE = "release"
    REFUND = "refund"


class TxStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FAILED = "failed"


class Transaction(Document):
    escrow: Link[Escrow]
    tx_hash: Indexed(str)
    chain_id: int = 84532
    tx_type: TxType
    from_address: str
    to_address: str
    amount: str  # base units
    block_number: int | None = None
    status: TxStatus = TxStatus.PENDING
    confirmations: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "transactions"
        indexes = [
            [("chain_id", 1), ("tx_hash", 1)],
            "escrow.$id",
        ]