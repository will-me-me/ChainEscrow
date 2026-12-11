from beanie import PydanticObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Query

from backend.api.v1.deps import get_current_user
from backend.models.escrow import Escrow
from backend.models.transaction import Transaction
from backend.models.user import User
from backend.schemas.transaction import TransactionOut

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("", response_model=list[TransactionOut])
async def list_transactions(
    escrow_id: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current: User = Depends(get_current_user),
) -> list[TransactionOut]:
    query = Transaction.find()
    if escrow_id:
        try:
            query = query.find(Transaction.escrow.ref.id == PydanticObjectId(escrow_id))
        except (InvalidId, TypeError):
            raise HTTPException(400, "Invalid escrow_id")
    docs = await query.sort(-Transaction.created_at).skip(skip).limit(limit).to_list()
    return [TransactionOut.from_doc(d) for d in docs]


@router.get("/{tx_hash}", response_model=TransactionOut)
async def get_transaction(
    tx_hash: str, current: User = Depends(get_current_user)
) -> TransactionOut:
    doc = await Transaction.find_one(Transaction.tx_hash == tx_hash.lower())
    if not doc:
        raise HTTPException(404, "Transaction not found")
    # Enrich link
    await doc.fetch_link(Transaction.escrow)
    return TransactionOut.from_doc(doc)