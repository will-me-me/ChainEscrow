import json
from datetime import datetime, timezone

from backend.core.paths import CONTRACTS_DIR
from web3 import Web3

from backend.core.config import settings
from backend.models.blockchain_event import BlockchainEvent
from backend.models.escrow import Escrow, EscrowStatus
from backend.models.indexer_state import IndexerState
from backend.models.milestone import Milestone, MilestoneStatus
from backend.models.transaction import Transaction, TxStatus, TxType
from backend.services.notification_service import notify_user

# Load ABI once
with open(CONTRACTS_DIR / "chain_escrow_abi.json") as f:
    ESCROW_ABI = json.load(f)

CONFIRMATIONS = 6
REORG_WINDOW = 64  # keep last N block hashes


class IndexerService:
    @staticmethod
    async def get_state() -> IndexerState:
        state = await IndexerState.find_one(
            IndexerState.chain_id == settings.CHAIN_ID
        )
        if not state:
            state = IndexerState(
                chain_id=settings.CHAIN_ID,
                last_processed_block=0,
                last_processed_block_hash="0x" + "0" * 64,
            )
            await state.insert()
        return state

    @staticmethod
    async def sync() -> dict:
        """Main entry point called by Celery beat."""
        w3 = Web3(Web3.HTTPProvider(settings.RPC_URL))
        if not w3.is_connected():
            return {"status": "rpc_unreachable"}

        state = await IndexerService.get_state()
        head = w3.eth.block_number
        safe_head = head - CONFIRMATIONS
        if safe_head <= state.last_processed_block:
            return {"status": "up_to_date", "head": head}

        # --- Reorg detection ---
        reorg_from = await IndexerService._detect_reorg(w3, state)
        if reorg_from is not None:
            await IndexerService._rollback_to(reorg_from)
            state.last_processed_block = reorg_from - 1
            state.last_processed_block_hash = "0x" + "0" * 64

        # --- Scan from cursor to safe_head ---
        start = state.last_processed_block + 1
        end = safe_head
        processed = 0
        for block_num in range(start, end + 1):
            block = w3.eth.get_block(block_num)
            count = await IndexerService._process_block(w3, block)
            processed += count
            # Update cursor
            state.last_processed_block = block_num
            state.last_processed_block_hash = block.hash.hex()
            state.recent_hashes[str(block_num)] = block.hash.hex()
            # Trim window
            if len(state.recent_hashes) > REORG_WINDOW:
                oldest = min(int(k) for k in state.recent_hashes)
                del state.recent_hashes[str(oldest)]

        state.updated_at = datetime.now(timezone.utc)
        await state.save()
        return {
            "status": "ok",
            "from": start,
            "to": end,
            "events": processed,
        }

    @staticmethod
    async def _detect_reorg(w3: Web3, state: IndexerState) -> int | None:
        """Compare stored hashes against chain. Return reorg block if mismatch."""
        for block_str, stored_hash in sorted(
            state.recent_hashes.items(), key=lambda x: int(x[0]), reverse=True
        ):
            block_num = int(block_str)
            try:
                chain_block = w3.eth.get_block(block_num)
            except Exception:
                continue
            if chain_block.hash.hex() != stored_hash:
                return block_num
        return None

    @staticmethod
    async def _rollback_to(block_num: int):
        """Delete indexed data from block_num onward."""
        await BlockchainEvent.find(
            BlockchainEvent.block_number >= block_num
        ).delete()
        # Revert escrow/milestone states that came from orphaned events
        # (simplified: mark transactions from those blocks as reorged)
        await Transaction.find(
            Transaction.block_number >= block_num
        ).update({"$set": {"status": TxStatus.FAILED}})

    @staticmethod
    async def _process_block(w3: Web3, block) -> int:
        """Fetch and process all escrow events in one block."""
        contract = w3.eth.contract(
            address=Web3.to_checksum_address(settings.ESCROW_CONTRACT_ADDRESS),
            abi=ESCROW_ABI,
        )
        # Get all logs from this contract in this block
        logs = w3.eth.get_logs({
            "fromBlock": block.number,
            "toBlock": block.number,
            "address": contract.address,
        })
        count = 0
        for log in logs:
            try:
                event = contract.events[log["topics"][0].hex()]().process_log(log)
            except Exception:
                continue
            dedup_key = (
                settings.CHAIN_ID,
                log["transactionHash"].hex(),
                log["logIndex"],
            )
            # Idempotency: insert only if not exists
            existing = await BlockchainEvent.find_one(
                BlockchainEvent.chain_id == dedup_key[0],
                BlockchainEvent.transaction_hash == dedup_key[1],
                BlockchainEvent.log_index == dedup_key[2],
            )
            if existing:
                continue
            doc = BlockchainEvent(
                chain_id=settings.CHAIN_ID,
                contract_address=contract.address.lower(),
                transaction_hash=dedup_key[1],
                block_number=block.number,
                block_hash=block.hash.hex(),
                log_index=dedup_key[2],
                event_name=event.event,
                event_data=dict(event.args),
            )
            await doc.insert()
            await IndexerService._dispatch(event, block)
            count += 1
        return count

    @staticmethod
    async def _dispatch(event, block):
        """Apply the event to application state."""
        name = event.event
        args = event.args

        if name == "EscrowFunded":
            escrow = await Escrow.find_one(
                Escrow.onchain_escrow_id == args["escrowId"],
                Escrow.chain_id == settings.CHAIN_ID,
            )
            if escrow and escrow.status == EscrowStatus.FUNDED:
                # Already funded, ignore
                return
            if escrow and escrow.status == EscrowStatus.CREATED:
                escrow.status = EscrowStatus.FUNDED
                await escrow.save()
                await notify_user(
                    str(escrow.freelancer.ref.id),
                    "Escrow funded",
                    f"Escrow for '{escrow.project.ref.title}' is now funded.",
                    "escrow_funded",
                    str(escrow.id),
                )

        elif name == "PaymentReleased":
            # Find milestone by escrow + index
            escrow = await Escrow.find_one(
                Escrow.onchain_escrow_id == args["escrowId"],
                Escrow.chain_id == settings.CHAIN_ID,
            )
            if escrow:
                ms = await Milestone.find_one(
                    Milestone.escrow.ref.id == escrow.id,
                    Milestone.onchain_index == args["milestoneIndex"],
                )
                if ms and ms.status != MilestoneStatus.RELEASED:
                    ms.status = MilestoneStatus.RELEASED
                    await ms.save()
                    await notify_user(
                        str(escrow.freelancer.ref.id),
                        "Payment released",
                        f"Payment for '{ms.title}' was released.",
                        "payment_released",
                        str(ms.id),
                    )