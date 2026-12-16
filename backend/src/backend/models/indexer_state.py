from datetime import datetime, timezone

from beanie import Document
from pydantic import Field


class IndexerState(Document):
    """Singleton document tracking the indexer cursor."""
    chain_id: int
    last_processed_block: int
    last_processed_block_hash: str
    # Recent block hashes for reorg detection (bounded window)
    recent_hashes: dict[int, str] = Field(default_factory=dict)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "indexer_state"
        indexes = ["chain_id"]