from datetime import datetime, timezone

from beanie import PydanticObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from web3 import Web3

from backend.core.config import settings
from backend.models.dispute import (
    Dispute,
    DisputeResolution,
    DisputeStatus,
)
from backend.models.escrow import Escrow
from backend.models.milestone import Milestone, MilestoneStatus
from backend.models.transaction import Transaction, TxStatus, TxType
from backend.models.user import User
from backend.services.notification_service import notify_user


class DisputeService:
    @staticmethod
    async def _get_or_404(dispute_id: str) -> Dispute:
        try:
            oid = PydanticObjectId(dispute_id)
        except (InvalidId, TypeError):
            raise HTTPException(404, "Dispute not found")
        doc = await Dispute.get(oid, fetch_links=True)
        if not doc:
            raise HTTPException(404, "Dispute not found")
        return doc

    @staticmethod
    async def open(initiator: User, payload) -> Dispute:
        try:
            escrow = await Escrow.get(
                PydanticObjectId(payload.escrow_id), fetch_links=True
            )
            milestone = await Milestone.get(
                PydanticObjectId(payload.milestone_id), fetch_links=True
            )
        except (InvalidId, TypeError):
            raise HTTPException(404, "Escrow or milestone not found")
        if not escrow or not milestone:
            raise HTTPException(404, "Escrow or milestone not found")
        if str(milestone.escrow.ref.id) != str(escrow.id):
            raise HTTPException(400, "Milestone does not belong to this escrow")

        if str(escrow.client.ref.id) != str(initiator.id) and \
           str(escrow.freelancer.ref.id) != str(initiator.id):
            raise HTTPException(403, "Only the client or freelancer can dispute")

        if milestone.status not in (
            MilestoneStatus.SUBMITTED, MilestoneStatus.APPROVED
        ):
            raise HTTPException(
                400, "Disputes can only be opened on submitted or approved milestones"
            )

        existing = await Dispute.find_one(
            Dispute.milestone.ref.id == milestone.id,
            Dispute.status == DisputeStatus.OPEN,
        )
        if existing:
            raise HTTPException(409, "An open dispute already exists")

        # Verify the openDispute() transaction succeeded on-chain
        w3 = Web3(Web3.HTTPProvider(settings.RPC_URL))
        receipt = w3.eth.wait_for_transaction_receipt(payload.tx_hash, timeout=120)
        if receipt.status != 1:
            raise HTTPException(400, "Open-dispute transaction failed on-chain")

        milestone.status = MilestoneStatus.DISPUTED
        await milestone.save()

        dispute = Dispute(
            escrow=escrow,
            milestone=milestone,
            initiated_by=initiator,
            reason=payload.reason,
            description=payload.description,
        )
        await dispute.insert()

        other = (
            escrow.freelancer.ref
            if str(escrow.client.ref.id) == str(initiator.id)
            else escrow.client.ref
        )
        await notify_user(
            str(other.id),
            "Dispute opened",
            f"A dispute was opened on '{milestone.title}'.",
            "dispute_opened",
            str(dispute.id),
        )
        return await DisputeService._get_or_404(str(dispute.id))

    @staticmethod
    async def add_evidence(user: User, dispute_id: str, payload) -> Dispute:
        dispute = await DisputeService._get_or_404(dispute_id)
        escrow = await Escrow.get(dispute.escrow.ref.id, fetch_links=True)
        if str(user.id) not in (
            str(escrow.client.ref.id), str(escrow.freelancer.ref.id)
        ):
            raise HTTPException(403, "Only escrow parties can submit evidence")
        if dispute.status != DisputeStatus.OPEN:
            raise HTTPException(400, "Dispute is already resolved")

        dispute.evidence.append(payload.url)
        await dispute.save()
        return dispute

    @staticmethod
    async def resolve(arbitrator: User, dispute_id: str, payload) -> Dispute:
        dispute = await DisputeService._get_or_404(dispute_id)
        if dispute.status != DisputeStatus.OPEN:
            raise HTTPException(400, "Dispute is already resolved")

        escrow = await Escrow.get(dispute.escrow.ref.id, fetch_links=True)
        milestone = await Milestone.get(dispute.milestone.ref.id, fetch_links=True)

        # Verify on-chain resolution transaction
        w3 = Web3(Web3.HTTPProvider(settings.RPC_URL))
        receipt = w3.eth.wait_for_transaction_receipt(payload.tx_hash, timeout=120)
        if receipt.status != 1:
            raise HTTPException(400, "Resolution transaction failed on-chain")

        dispute.status = DisputeStatus.RESOLVED
        dispute.resolution = payload.resolution
        dispute.resolution_tx_hash = payload.tx_hash.lower()
        dispute.resolved_by = arbitrator
        dispute.resolved_at = datetime.now(timezone.utc)
        await dispute.save()

        milestone.status = MilestoneStatus.RELEASED
        await milestone.save()

        # Record the transaction
        tx = Transaction(
            escrow=escrow,
            tx_hash=payload.tx_hash.lower(),
            chain_id=settings.CHAIN_ID,
            tx_type=TxType.RELEASE,
            from_address=escrow.contract_address,
            to_address=(
                escrow.freelancer.ref.address
                if payload.resolution == DisputeResolution.RELEASE
                else ""
            ),
            amount=milestone.amount,
            block_number=receipt.blockNumber,
            status=TxStatus.CONFIRMED,
            confirmations=1,
        )
        await tx.insert()

        # Check if all milestones released -> complete escrow
        all_ms = await Milestone.find(
            Milestone.escrow.ref.id == escrow.id
        ).to_list()
        from backend.models.escrow import EscrowStatus
        if all(m.status == MilestoneStatus.RELEASED for m in all_ms):
            escrow.status = EscrowStatus.COMPLETED
            await escrow.save()

        verb = "released to the freelancer" if payload.resolution == DisputeResolution.RELEASE else "refunded to the client"
        for target in (escrow.client.ref.id, escrow.freelancer.ref.id):
            await notify_user(
                str(target),
                "Dispute resolved",
                f"Dispute on '{milestone.title}' was {verb}.",
                "dispute_resolved",
                str(dispute.id),
            )
        return dispute