from datetime import datetime, timezone

from backend.models.transaction import Transaction, TxStatus, TxType
from beanie import PydanticObjectId
from fastapi import HTTPException,status
from web3 import Web3

from backend.core.config import settings
from backend.models.escrow import Escrow, EscrowStatus
from backend.models.milestone import Milestone, MilestoneStatus
from backend.models.user import User
from backend.services.notification_service import notify_user


class MilestoneService:
    @staticmethod
    async def submit(freelancer: User, milestone_id: str) -> Milestone:
        m = await Milestone.get(PydanticObjectId(milestone_id), fetch_links=True)
        if not m:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Milestone not found")
        escrow = await Escrow.get(m.escrow.ref.id, fetch_links=True)
        if str(escrow.freelancer.ref.id) != str(freelancer.id):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not your escrow")
        if m.status != MilestoneStatus.PENDING:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Milestone not in pending state")

        m.status = MilestoneStatus.SUBMITTED
        m.submitted_at = datetime.now(timezone.utc)
        await m.save()

        await notify_user(
            str(escrow.client.ref.id),
            "Milestone submitted",
            f"'{m.title}' is ready for review.",
            "milestone_submitted",
            str(m.id),
        )
        return m

    @staticmethod
    async def approve(client: User, milestone_id: str) -> Milestone:
        m = await Milestone.get(PydanticObjectId(milestone_id), fetch_links=True)
        if not m:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Milestone not found")
        escrow = await Escrow.get(m.escrow.ref.id, fetch_links=True)
        if str(escrow.client.ref.id) != str(client.id):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not your escrow")
        if m.status != MilestoneStatus.SUBMITTED:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Milestone not in submitted state")

        m.status = MilestoneStatus.APPROVED
        m.approved_at = datetime.now(timezone.utc)
        await m.save()

        await notify_user(
            str(escrow.freelancer.ref.id),
            "Milestone approved",
            f"'{m.title}' was approved. Payment can be released.",
            "milestone_approved",
            str(m.id),
        )
        return m

    @staticmethod
    async def confirm_release(milestone_id: str, tx_hash: str) -> Milestone:
        m = await Milestone.get(PydanticObjectId(milestone_id), fetch_links=True)
        escrow = await Escrow.get(m.escrow.ref.id, fetch_links=True)

        w3 = Web3(Web3.HTTPProvider(settings.RPC_URL))
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
        if receipt.status != 1:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Transaction failed")

        m.status = MilestoneStatus.RELEASED
        await m.save()
        transaction = Transaction(
            escrow=escrow,
            tx_hash=tx_hash.lower(),
            chain_id=settings.CHAIN_ID,
            tx_type=TxType.RELEASE,
            from_address=escrow.contract_address,
            to_address="",  # could look up freelancer wallet, or parse from event
            amount=m.amount,
            block_number=receipt.blockNumber,
            status=TxStatus.CONFIRMED,
            confirmations=1,
        )
        await transaction.insert()

        # Check if all released -> escrow completed
        all_ms = await Milestone.find(Milestone.escrow.ref.id == escrow.id).to_list()
        if all(x.status == MilestoneStatus.RELEASED for x in all_ms):
            escrow.status = EscrowStatus.COMPLETED
            await escrow.save()

        await notify_user(
            str(escrow.freelancer.ref.id),
            "Payment released",
            f"Payment for '{m.title}' has been released to your wallet.",
            "payment_released",
            str(m.id),
        )
        return m