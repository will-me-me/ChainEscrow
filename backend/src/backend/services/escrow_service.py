import json
from decimal import Decimal

from backend.models.transaction import Transaction, TxType, TxStatus
from beanie import PydanticObjectId
from fastapi import HTTPException, status
from web3 import Web3

from backend.core.config import settings
from backend.models.escrow import Escrow, EscrowStatus
from backend.models.milestone import Milestone
from backend.models.project import Project
from backend.models.proposal import Proposal, ProposalStatus
from backend.models.user import User
from backend.models.wallet import Wallet
from backend.services.notification_service import notify_user


class EscrowService:
    @staticmethod
    async def create_from_proposal(client: User, proposal_id: str, milestones:list| None = None) -> Escrow:
        proposal = await Proposal.get(PydanticObjectId(proposal_id), fetch_links=True)
        if not proposal:
            raise HTTPException(404, "Proposal not found")
        if proposal.status != ProposalStatus.ACCEPTED:
            raise HTTPException(400, "Proposal must be accepted first")

        project = await Project.get(proposal.project.ref.id, fetch_links=True)
        if str(project.client.ref.id) != str(client.id):
            raise HTTPException(403, "Not your project")

        # Ensure client has a verified wallet
        client_wallet = await Wallet.find_one(
            Wallet.user.ref.id == client.id, Wallet.chain_id == settings.CHAIN_ID
        )
        freelancer_wallet = await Wallet.find_one(
            Wallet.user.ref.id == proposal.freelancer.ref.id,
            Wallet.chain_id == settings.CHAIN_ID,
        )
        if not client_wallet or not freelancer_wallet:
            raise HTTPException(400, "Both parties must link a wallet first")

        existing = await Escrow.find_one(Escrow.project.ref.id == project.id)
        if existing:
            raise HTTPException(409, "Escrow already exists for this project")

        # Convert decimal amount to base units (USDC = 6 decimals)
        amount_base = int(Decimal(proposal.proposed_amount) * 10**6)

        if milestones:
            ms_total = sum(int(m.amount) for m in milestones)
            if ms_total != amount_base:
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST,
                    f"Milestone sum ({ms_total}) != total ({amount_base})"
                )
            ms_total = [int(m.amount) for m in milestones]

        else:
            ms_amounts = [amount_base]  # single milestone for full amount

                   
        escrow = Escrow(
            project=project,
            client=client,
            freelancer=proposal.freelancer,
            contract_address=settings.ESCROW_CONTRACT_ADDRESS,
            chain_id=settings.CHAIN_ID,
            onchain_escrow_id=-1,  # set after on-chain creation
            total_amount=str(amount_base),
            token_address="0x49beE1Bca5d15Fb0963117923403F9498119a9Ce",  # mock USDC
        )
        await escrow.insert()
        from backend.models.milestone import Milestone, MilestoneStatus
        if milestones:
            for i, m in enumerate(milestones):
                await Milestone(
                    escrow=escrow,
                    onchain_index=i,
                    title=m.title,
                    description=m.description,
                    amount=m.amount,
                    status=MilestoneStatus.PENDING,
                ).insert()
        else:
            await Milestone(
                escrow=escrow,
                onchain_index=0,
                title="Full delivery",
                description="Single-milestone escrow",
                amount=str(amount_base),
                status=MilestoneStatus.PENDING,
            ).insert()
        return await Escrow.get(escrow.id, fetch_links=True)

    @staticmethod
    async def confirm_funding(escrow_id: str, tx_hash: str) -> Escrow:
        """Verify on-chain funding via transaction receipt."""
        escrow = await Escrow.get(PydanticObjectId(escrow_id), fetch_links=True)
        if not escrow:
            raise HTTPException(404, "Escrow not found")
        if escrow.status != EscrowStatus.CREATED:
            raise HTTPException(400, "Escrow already processed")

        w3 = Web3(Web3.HTTPProvider(settings.RPC_URL))
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
        if receipt.status != 1:
            raise HTTPException(400, "Transaction reverted on-chain")

        # Parse EscrowFunded event from logs
        escrow_contract = w3.eth.contract(
            address=Web3.to_checksum_address(settings.ESCROW_CONTRACT_ADDRESS),
            abi=json.loads(ESCROW_ABI),  # load ABI from file
        )
        funded_events = escrow_contract.events.EscrowFunded().process_receipt(receipt)
        if not funded_events:
            raise HTTPException(400, "No EscrowFunded event in transaction")

        event = funded_events[0]
        escrow.onchain_escrow_id = event["args"]["escrowId"]
        escrow.status = EscrowStatus.FUNDED
        await escrow.save()
        transa_ction = Transaction(
            escrow=escrow,
            tx_hash=tx_hash.lower(),
            chain_id=settings.CHAIN_ID,
            tx_type=TxType.FUNDING,
            from_address=event["args"]["client"] if "client" in event["args"] else "",
            to_address=escrow.contract_address,
            amount=str(event["args"]["amount"]),
            block_number=receipt.blockNumber,
            status=TxStatus.CONFIRMED,
            confirmations=1,
        )
        await transa_ction.insert()

        # Notify freelancer via WebSocket (Phase 4C)
        await notify_user(
            str(escrow.freelancer.ref.id),
            "Escrow funded",
            f"Escrow for '{escrow.project.ref.title}' has been funded.",
            "escrow_funded",
            str(escrow.id),
        )
        return escrow
    
    @staticmethod
    async def get_or_404(escrow_id: str) -> Escrow:
        escrow = await Escrow.get(PydanticObjectId(escrow_id), fetch_links=True)
        if not escrow:
            raise HTTPException(404, "Escrow not found")
        return escrow
    
    @staticmethod
    async def list_milestones(escrow_id: str) -> list["Milestone"]:
        from backend.models.milestone import Milestone
        escrow = await EscrowService.get_or_404(escrow_id)
        return (
            await Milestone.find(Milestone.escrow.ref.id == escrow.id)
            .sort(+Milestone.onchain_index)
            .to_list()
        )
    
    @staticmethod
    async def get_parties(escrow_id: str) -> dict:
        escrow = await EscrowService.get_or_404(escrow_id)
        client_wallet = await Wallet.find_one(
            Wallet.user.ref.id == escrow.client.ref.id,
            Wallet.chain_id == settings.CHAIN_ID,
        )
        freelancer_wallet = await Wallet.find_one(
            Wallet.user.ref.id == escrow.freelancer.ref.id,
            Wallet.chain_id == settings.CHAIN_ID,
        )
        if not client_wallet or not freelancer_wallet:
            raise HTTPException(
                400, "Both parties must have a linked wallet before funding"
            )
        # Arbitrator: from settings for MVP
        return {
            "client_wallet": client_wallet.address,
            "freelancer_wallet": freelancer_wallet.address,
            "arbitrator_wallet": settings.ARBITRATOR_WALLET,
        }

    
