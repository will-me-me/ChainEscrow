from datetime import datetime, timezone

from beanie import Document, Indexed
from pydantic import Field


class BlockchainEvent(Document):
    chain_id: int
    contract_address: str
    transaction_hash: str
    block_number: int
    block_hash: str
    log_index: int
    event_name: str
    event_data: dict
    processing_status: str = "processed"  # processed | failed
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "blockchain_events"
        indexes = [
            # THE critical dedup index
            [("chain_id", 1), ("transaction_hash", 1), ("log_index", 1)],
            "block_number",
            "event_name",
            "processing_status",
        ]