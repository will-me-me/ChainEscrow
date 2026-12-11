from datetime import datetime

from pydantic import BaseModel
from beanie import Link
from backend.models.transaction import TxStatus, TxType


class TransactionOut(BaseModel):
    id: str
    escrow_id: str
    tx_hash: str
    chain_id: int
    tx_type: TxType
    from_address: str
    to_address: str
    amount: str
    block_number: int | None
    status: TxStatus
    confirmations: int
    created_at: datetime

    @classmethod
    def from_doc(cls, doc) -> "TransactionOut":
        escrow = doc.escrow
        escrow_id = escrow.ref.id if isinstance(escrow, Link) else escrow.id
        return cls(
            id=str(doc.id),
            escrow_id=str(escrow_id),
            tx_hash=doc.tx_hash,
            chain_id=doc.chain_id,
            tx_type=doc.tx_type,
            from_address=doc.from_address,
            to_address=doc.to_address,
            amount=doc.amount,
            block_number=doc.block_number,
            status=doc.status,
            confirmations=doc.confirmations,
            created_at=doc.created_at,
        )