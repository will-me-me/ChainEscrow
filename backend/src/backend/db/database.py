from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import AsyncMongoClient
from backend.core.config import settings
from backend.models.user import User
from backend.models.wallet import Wallet
from backend.models.proposal import Proposal
from backend.models.project import Project
from backend.models.escrow import Escrow
from backend.models.milestone import Milestone
from backend.models.notification import Notification
from backend.models.transaction import Transaction
from backend.models.dispute import Dispute
from backend.models.blockchain_event import BlockchainEvent
from backend.models.indexer_state import IndexerState

_client: AsyncIOMotorClient | None = None


async def init_db() -> None:
    global _client
    _client = AsyncIOMotorClient(settings.MONGODB_URL)
    await init_beanie(
        database=_client[settings.MONGODB_DB],
        document_models=[User, Wallet, Proposal, Project, Escrow, Milestone, Notification, Transaction, Dispute, BlockchainEvent, IndexerState]
    )

def get_client() -> AsyncIOMotorClient:
    if _client is None:
        raise RuntimeError("Database not initialized — call init_db() first")
    return _client

async def close_db() -> None:
    print("Closing database connection...")
    if _client:

        print("Closing MongoDB client...")
        _client.close()

