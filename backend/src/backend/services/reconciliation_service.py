import json
from datetime import datetime, timezone

from backend.core.paths import CONTRACTS_DIR
from web3 import Web3

from backend.core.config import settings
from backend.models.escrow import Escrow, EscrowStatus
from backend.models.milestone import Milestone, MilestoneStatus
from backend.models.transaction import Transaction, TxStatus

with open(CONTRACTS_DIR / "chain_escrow_abi.json") as f:
    ESCROW_ABI = json.load(f)


class ReconciliationService:
    @staticmethod
    async def verify_escrow(escrow_id: str) -> dict:
        """Compare MongoDB escrow state against on-chain state."""
        from beanie import PydanticObjectId
        escrow = await Escrow.get(PydanticObjectId(escrow_id), fetch_links=True)
        if not escrow:
            return {
                "ok": False,
                "escrow_id": escrow_id,
                "onchain_id": None,
                "discrepancies": [],
                "error": "Escrow not found",
                "checked_at": datetime.now(timezone.utc).isoformat(),

            }

        w3 = Web3(Web3.HTTPProvider(settings.RPC_URL))
        contract = w3.eth.contract(
            address=Web3.to_checksum_address(settings.ESCROW_CONTRACT_ADDRESS),
            abi=ESCROW_ABI,
        )

        try:
            onchain = contract.functions.escrows(escrow.onchain_escrow_id).call()
        except Exception as e:
            return {
                    "ok": False,
                    "escrow_id": escrow_id,
                    "onchain_id": escrow.onchain_escrow_id,
                    "discrepancies": [],
                    "error": f"Contract call failed: {e}",
                    "checked_at": datetime.now(timezone.utc).isoformat(),
            }

        # onchain tuple: (client, freelancer, arbitrator, token, totalAmount,
        #                fundedAmount, releasedAmount, status, milestones)
        discrepancies = []

        db_total = int(escrow.total_amount)
        chain_total = onchain[4]
        if db_total != chain_total:
            discrepancies.append({
                "field": "total_amount",
                "db": str(db_total),
                "chain": str(chain_total),
            })

        db_status = escrow.status.value
        chain_status_map = {
            0: "created", 1: "funded", 2: "active",
            3: "completed", 4: "disputed", 5: "refunded", 6: "cancelled",
        }
        chain_status = chain_status_map.get(onchain[7], "unknown")
        if db_status != chain_status and not (
            db_status == "disputed" and chain_status == "disputed"
        ):
            discrepancies.append({
                "field": "status",
                "db": db_status,
                "chain": chain_status,
            })

        # Verify milestones
        db_ms = await Milestone.find(
            Milestone.escrow.ref.id == escrow.id
        ).sort(+Milestone.onchain_index).to_list()
        chain_ms = onchain[8]
        if len(db_ms) != len(chain_ms):
            discrepancies.append({
                "field": "milestone_count",
                "db": len(db_ms),
                "chain": len(chain_ms),
            })
        else:
            for i, (db_m, chain_m) in enumerate(zip(db_ms, chain_ms)):
                # chain_m: (amount, status)
                if int(db_m.amount) != chain_m[0]:
                    discrepancies.append({
                        "field": f"milestone[{i}].amount",
                        "db": db_m.amount,
                        "chain": str(chain_m[0]),
                    })
                chain_ms_status = ["pending", "submitted", "approved", "released", "disputed"][chain_m[1]]
                if db_m.status.value != chain_ms_status:
                    discrepancies.append({
                        "field": f"milestone[{i}].status",
                        "db": db_m.status.value,
                        "chain": chain_ms_status,
                    })

        return {
            "ok": len(discrepancies) == 0,
            "escrow_id": escrow_id,
            "onchain_id": escrow.onchain_escrow_id,
            "discrepancies": discrepancies,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    async def verify_all() -> dict:
        """Verify every non-terminal escrow. Called by admin dashboard."""
        escrows = await Escrow.find(
            Escrow.status != EscrowStatus.COMPLETED,
            Escrow.status != EscrowStatus.REFUNDED,
        ).to_list()
        results = []
        for e in escrows:
            r = await ReconciliationService.verify_escrow(str(e.id))
            results.append(r)
        return {
            "total": len(results),
            "ok": sum(1 for r in results if r["ok"]),
            "drifted": sum(1 for r in results if not r["ok"]),
            "results": results,
        }

    @staticmethod
    async def reconcile_escrow(escrow_id: str) -> dict:
        """Force MongoDB to match chain state for one escrow."""
        from beanie import PydanticObjectId
        escrow = await Escrow.get(PydanticObjectId(escrow_id), fetch_links=True)
        if not escrow:
            return {"ok": False, "error": "Not found"}

        w3 = Web3(Web3.HTTPProvider(settings.RPC_URL))
        contract = w3.eth.contract(
            address=Web3.to_checksum_address(settings.ESCROW_CONTRACT_ADDRESS),
            abi=ESCROW_ABI,
        )
        onchain = contract.functions.escrows(escrow.onchain_escrow_id).call()

        chain_status_map = {
            0: EscrowStatus.CREATED, 1: EscrowStatus.FUNDED,
            2: EscrowStatus.ACTIVE, 3: EscrowStatus.COMPLETED,
            4: EscrowStatus.DISPUTED, 5: EscrowStatus.REFUNDED,
            6: EscrowStatus.CREATED,
        }
        escrow.status = chain_status_map.get(onchain[7], escrow.status)
        await escrow.save()

        # Sync milestones
        db_ms = await Milestone.find(
            Milestone.escrow.ref.id == escrow.id
        ).sort(+Milestone.onchain_index).to_list()
        chain_ms = onchain[8]
        ms_status_map = {
            0: MilestoneStatus.PENDING, 1: MilestoneStatus.SUBMITTED,
            2: MilestoneStatus.APPROVED, 3: MilestoneStatus.RELEASED,
            4: MilestoneStatus.DISPUTED,
        }
        for db_m, chain_m in zip(db_ms, chain_ms):
            db_m.status = ms_status_map.get(chain_m[1], db_m.status)
            await db_m.save()

        return {"ok": True, "escrow_id": escrow_id}