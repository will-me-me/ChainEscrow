"""
Seed the ChainEscrow database with test data.

Usage:
    cd backend && uv run python scripts/seed.py
    cd backend && uv run python scripts/seed.py --reset
    cd backend && uv run python scripts/seed.py --verbose

Credentials created (password for all: supersecret123):
    client@test.com      role=client
    freelancer@test.com  role=freelancer
    arb@test.com         role=arbitrator
    admin@test.com       role=admin
    freelancer2@test.com role=freelancer
"""

import argparse
import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone

# Allow running from repo root or backend dir
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient

from backend.core.config import settings
from backend.core.security import hash_password
from backend.models.blockchain_event import BlockchainEvent
from backend.models.dispute import Dispute, DisputeResolution, DisputeStatus
from backend.models.escrow import Escrow, EscrowStatus
from backend.models.indexer_state import IndexerState
from backend.models.milestone import Milestone, MilestoneStatus
from backend.models.notification import Notification
from backend.models.project import Budget, Project, ProjectStatus
from backend.models.proposal import Proposal, ProposalStatus
from backend.models.transaction import Transaction, TxStatus, TxType
from backend.models.user import User, UserRole
from backend.models.wallet import Wallet

PASSWORD = "supersecret123"
USDC = "0x49beE1Bca5d15Fb0963117923403F9498119a9Ce"
CONTRACT = settings.ESCROW_CONTRACT_ADDRESS or "0x0000000000000000000000000000000000000001"

# Fake addresses for the seeded wallets — 0x-prefixed, lowercase, 40 hex chars
WALLET_CLIENT = "0x1111111111111111111111111111111111111111"
WALLET_FREELANCER = "0x2222222222222222222222222222222222222222"
WALLET_FREELANCER2 = "0x3333333333333333333333333333333333333333"
WALLET_ARB = "0x4444444444444444444444444444444444444444"
WALLET_ADMIN = "0x5555555555555555555555555555555555555555"


def now() -> datetime:
    return datetime.now(timezone.utc)


async def reset_collections() -> None:
    """Drop all documents (dev only — never call in prod)."""
    for model in [
        Notification, Transaction, Dispute, Milestone, Escrow,
        Proposal, Project, Wallet, User,
        BlockchainEvent, IndexerState,
    ]:
        await model.delete_all()


async def create_users(verbose: bool = False) -> dict[str, User]:
    pw = hash_password(PASSWORD)

    users = {
        "client": User(
            full_name="Alice Client",
            email="client@test.com",
            password_hash=pw,
            role=UserRole.CLIENT,
            is_verified=True,
            bio="Startup founder looking for reliable developers.",
            skills=[],
        ),
        "freelancer": User(
            full_name="Bob Freelancer",
            email="freelancer@test.com",
            password_hash=pw,
            role=UserRole.FREELANCER,
            is_verified=True,
            bio="Full-stack developer, 8 years of experience.",
            skills=["Python", "FastAPI", "Nuxt", "Solidity"],
        ),
        "freelancer2": User(
            full_name="Carol Freelancer",
            email="freelancer2@test.com",
            password_hash=pw,
            role=UserRole.FREELANCER,
            is_verified=True,
            bio="Frontend specialist, Vue/Nuxt expert.",
            skills=["Nuxt", "CSS", "TypeScript", "Vuetify"],
        ),
        "arb": User(
            full_name="Arb One",
            email="arb@test.com",
            password_hash=pw,
            role=UserRole.ARBITRATOR,
            is_verified=True,
        ),
        "admin": User(
            full_name="Admin User",
            email="admin@test.com",
            password_hash=pw,
            role=UserRole.ADMIN,
            is_verified=True,
        ),
    }

    for u in users.values():
        await u.insert()

    if verbose:
        print(f"  Created {len(users)} users")
    return users


async def create_wallets(users: dict[str, User], verbose: bool = False) -> dict[str, Wallet]:
    mapping = {
        "client": WALLET_CLIENT,
        "freelancer": WALLET_FREELANCER,
        "freelancer2": WALLET_FREELANCER2,
        "arb": WALLET_ARB,
        "admin": WALLET_ADMIN,
    }
    wallets = {}
    for key, addr in mapping.items():
        w = Wallet(
            user=users[key],
            address=addr,
            chain_id=settings.CHAIN_ID,
            is_primary=True,
            is_verified=True,
        )
        await w.insert()
        wallets[key] = w

    if verbose:
        print(f"  Created {len(wallets)} wallets")
    return wallets


async def create_projects(users: dict[str, User], verbose: bool = False) -> list[Project]:
    projects = [
        Project(
            client=users["client"],
            title="Build a landing page for a SaaS product",
            description=(
                "We need a responsive marketing site with hero, features, "
                "pricing, and contact sections. Must be fast and SEO-friendly."
            ),
            skills=["Nuxt", "CSS", "Vuetify"],
            budget=Budget(amount="800", token="USDC", token_address=USDC),
            deadline=now() + timedelta(days=30),
            status=ProjectStatus.OPEN,
        ),
        Project(
            client=users["client"],
            title="Smart contract escrow — Solidity audit",
            description=(
                "Review and audit our escrow smart contract for security "
                "issues. Deliver a written report with findings and fixes."
            ),
            skills=["Solidity", "Foundry", "Security"],
            budget=Budget(amount="1500", token="USDC", token_address=USDC),
            deadline=now() + timedelta(days=45),
            status=ProjectStatus.OPEN,
        ),
        Project(
            client=users["client"],
            title="Backend API for a marketplace",
            description=(
                "Build a FastAPI backend with auth, projects, and payment "
                "endpoints. MongoDB + Beanie. WebSocket notifications."
            ),
            skills=["Python", "FastAPI", "MongoDB"],
            budget=Budget(amount="2000", token="USDC", token_address=USDC),
            deadline=now() + timedelta(days=60),
            status=ProjectStatus.IN_PROGRESS,
        ),
        Project(
            client=users["client"],
            title="Logo and brand identity",
            description=(
                "Design a modern logo and brand guidelines for a fintech "
                "startup. Includes color palette, typography, and usage."
            ),
            skills=["Design", "Branding"],
            budget=Budget(amount="500", token="USDC", token_address=USDC),
            deadline=now() + timedelta(days=20),
            status=ProjectStatus.COMPLETED,
        ),
    ]
    for p in projects:
        await p.insert()

    if verbose:
        print(f"  Created {len(projects)} projects")
    return projects


async def create_proposals(
    users: dict[str, User], projects: list[Project], verbose: bool = False
) -> list[Proposal]:
    proposals = [
        Proposal(
            project=projects[0],
            freelancer=users["freelancer"],
            cover_letter=(
                "I have shipped 20+ Nuxt marketing sites and can deliver "
                "this in 2 weeks with full responsiveness and SEO."
            ),
            proposed_amount="750",
            estimated_days=14,
            status=ProposalStatus.ACCEPTED,
        ),
        Proposal(
            project=projects[0],
            freelancer=users["freelancer2"],
            cover_letter=(
                "Frontend is my specialty. I will deliver pixel-perfect "
                "designs with Vuetify components and clean CSS."
            ),
            proposed_amount="820",
            estimated_days=10,
            status=ProposalStatus.REJECTED,
        ),
        Proposal(
            project=projects[1],
            freelancer=users["freelancer"],
            cover_letter=(
                "I have audited 5+ Solidity contracts. Deliver a full "
                "report with critical/high/medium/low findings."
            ),
            proposed_amount="1400",
            estimated_days=20,
            status=ProposalStatus.PENDING,
        ),
        Proposal(
            project=projects[2],
            freelancer=users["freelancer"],
            cover_letter=(
                "I built similar marketplaces in the past. FastAPI + Mongo "
                "with clean architecture, tests, and WS notifications."
            ),
            proposed_amount="2000",
            estimated_days=45,
            status=ProposalStatus.ACCEPTED,
        ),
        Proposal(
            project=projects[3],
            freelancer=users["freelancer2"],
            cover_letter=(
                "I will design a modern, memorable brand identity for you, "
                "including logo, guidelines, and ready-to-use files."
            ),
            proposed_amount="500",
            estimated_days=10,
            status=ProposalStatus.ACCEPTED,
        ),
    ]
    for p in proposals:
        await p.insert()

    if verbose:
        print(f"  Created {len(proposals)} proposals")
    return proposals


async def create_escrows(
    users: dict[str, User],
    projects: list[Project],
    verbose: bool = False,
) -> list[Escrow]:
    """Three escrows: one active (multi-milestone), one disputed, one completed."""
    escrows = [
        Escrow(
            project=projects[2],
            client=users["client"],
            freelancer=users["freelancer"],
            contract_address=CONTRACT,
            chain_id=settings.CHAIN_ID,
            onchain_escrow_id=0,
            total_amount="2000_000_000",  # 2000 USDC in base units (6 decimals)
            token_address=USDC,
            status=EscrowStatus.ACTIVE,
        ),
        Escrow(
            project=projects[1],
            client=users["client"],
            freelancer=users["freelancer"],
            contract_address=CONTRACT,
            chain_id=settings.CHAIN_ID,
            onchain_escrow_id=1,
            total_amount="1400_000_000",
            token_address=USDC,
            status=EscrowStatus.DISPUTED,
        ),
        Escrow(
            project=projects[3],
            client=users["client"],
            freelancer=users["freelancer2"],
            contract_address=CONTRACT,
            chain_id=settings.CHAIN_ID,
            onchain_escrow_id=2,
            total_amount="500_000_000",
            token_address=USDC,
            status=EscrowStatus.COMPLETED,
        ),
    ]
    for e in escrows:
        await e.insert()

    if verbose:
        print(f"  Created {len(escrows)} escrows")
    return escrows


async def create_milestones(escrows: list[Escrow], verbose: bool = False) -> list[Milestone]:
    """Milestones for each escrow, covering pending/submitted/approved/released/disputed."""
    milestones = [
        # Escrow 0 (active) — 3 milestones: one released, one submitted, one pending
        Milestone(
            escrow=escrows[0],
            onchain_index=0,
            title="Backend API foundation",
            description="Auth, projects, proposals endpoints",
            amount="600_000_000",
            status=MilestoneStatus.RELEASED,
            submitted_at=now() - timedelta(days=15),
            approved_at=now() - timedelta(days=14),
        ),
        Milestone(
            escrow=escrows[0],
            onchain_index=1,
            title="Escrow + milestone flows",
            description="Escrow creation, funding, milestone lifecycle",
            amount="800_000_000",
            status=MilestoneStatus.SUBMITTED,
            submitted_at=now() - timedelta(days=2),
        ),
        Milestone(
            escrow=escrows[0],
            onchain_index=2,
            title="WebSocket + indexer",
            description="Real-time notifications and blockchain event indexer",
            amount="600_000_000",
            status=MilestoneStatus.PENDING,
        ),

        # Escrow 1 (disputed) — 2 milestones: one disputed, one pending
        Milestone(
            escrow=escrows[1],
            onchain_index=0,
            title="Security audit report",
            description="Full audit with findings and recommendations",
            amount="700_000_000",
            status=MilestoneStatus.DISPUTED,
            submitted_at=now() - timedelta(days=5),
        ),
        Milestone(
            escrow=escrows[1],
            onchain_index=1,
            title="Re-audit after fixes",
            description="Re-audit and final report after fixes",
            amount="700_000_000",
            status=MilestoneStatus.PENDING,
        ),

        # Escrow 2 (completed) — 2 milestones, both released
        Milestone(
            escrow=escrows[2],
            onchain_index=0,
            title="Logo concepts",
            description="Three initial logo concepts",
            amount="250_000_000",
            status=MilestoneStatus.RELEASED,
            submitted_at=now() - timedelta(days=20),
            approved_at=now() - timedelta(days=19),
        ),
        Milestone(
            escrow=escrows[2],
            onchain_index=1,
            title="Brand guidelines",
            description="Full brand guidelines document",
            amount="250_000_000",
            status=MilestoneStatus.RELEASED,
            submitted_at=now() - timedelta(days=8),
            approved_at=now() - timedelta(days=7),
        ),
    ]
    for m in milestones:
        await m.insert()

    if verbose:
        print(f"  Created {len(milestones)} milestones")
    return milestones


async def create_disputes(
    users: dict[str, User],
    escrows: list[Escrow],
    milestones: list[Milestone],
    verbose: bool = False,
) -> list[Dispute]:
    disputes = [
        Dispute(
            escrow=escrows[1],
            milestone=milestones[3],  # the disputed milestone
            initiated_by=users["client"],
            reason="Audit findings are too superficial",
            description=(
                "The report lists only 2 issues, but I expected a deep audit "
                "with at least 5 findings given the size of the contract."
            ),
            evidence=[
                "https://example.com/expected-audit-standard",
            ],
            status=DisputeStatus.OPEN,
        ),
    ]
    for d in disputes:
        await d.insert()

    if verbose:
        print(f"  Created {len(disputes)} disputes")
    return disputes


async def create_transactions(
    escrows: list[Escrow], verbose: bool = False
) -> list[Transaction]:
    txs = [
        # Escrow 0 — funding + 1 release
        Transaction(
            escrow=escrows[0],
            tx_hash="0x" + "a1" * 32,
            chain_id=settings.CHAIN_ID,
            tx_type=TxType.FUNDING,
            from_address=WALLET_CLIENT,
            to_address=CONTRACT,
            amount="2000_000_000",
            block_number=15_000_000,
            status=TxStatus.CONFIRMED,
            confirmations=100,
        ),
        Transaction(
            escrow=escrows[0],
            tx_hash="0x" + "a2" * 32,
            chain_id=settings.CHAIN_ID,
            tx_type=TxType.RELEASE,
            from_address=CONTRACT,
            to_address=WALLET_FREELANCER,
            amount="600_000_000",
            block_number=15_001_000,
            status=TxStatus.CONFIRMED,
            confirmations=50,
        ),
        # Escrow 1 — funding only (dispute blocks release)
        Transaction(
            escrow=escrows[1],
            tx_hash="0x" + "b1" * 32,
            chain_id=settings.CHAIN_ID,
            tx_type=TxType.FUNDING,
            from_address=WALLET_CLIENT,
            to_address=CONTRACT,
            amount="1400_000_000",
            block_number=15_002_000,
            status=TxStatus.CONFIRMED,
            confirmations=30,
        ),
        # Escrow 2 — funding + 2 releases
        Transaction(
            escrow=escrows[2],
            tx_hash="0x" + "c1" * 32,
            chain_id=settings.CHAIN_ID,
            tx_type=TxType.FUNDING,
            from_address=WALLET_CLIENT,
            to_address=CONTRACT,
            amount="500_000_000",
            block_number=15_003_000,
            status=TxStatus.CONFIRMED,
            confirmations=200,
        ),
        Transaction(
            escrow=escrows[2],
            tx_hash="0x" + "c2" * 32,
            chain_id=settings.CHAIN_ID,
            tx_type=TxType.RELEASE,
            from_address=CONTRACT,
            to_address=WALLET_FREELANCER2,
            amount="250_000_000",
            block_number=15_003_500,
            status=TxStatus.CONFIRMED,
            confirmations=180,
        ),
        Transaction(
            escrow=escrows[2],
            tx_hash="0x" + "c3" * 32,
            chain_id=settings.CHAIN_ID,
            tx_type=TxType.RELEASE,
            from_address=CONTRACT,
            to_address=WALLET_FREELANCER2,
            amount="250_000_000",
            block_number=15_004_000,
            status=TxStatus.CONFIRMED,
            confirmations=150,
        ),
    ]
    for t in txs:
        await t.insert()

    if verbose:
        print(f"  Created {len(txs)} transactions")
    return txs


async def create_notifications(
    users: dict[str, User], verbose: bool = False
) -> list[Notification]:
    """Notifications covering multiple types, some read and some unread."""
    notifications = [
        Notification(
            user_id=str(users["client"].id),
            title="Milestone submitted",
            message="Bob Freelancer submitted 'Escrow + milestone flows' for review.",
            type="milestone_submitted",
            is_read=False,
        ),
        Notification(
            user_id=str(users["client"].id),
            title="Dispute opened",
            message="You opened a dispute on 'Security audit report'.",
            type="dispute_opened",
            is_read=True,
        ),
        Notification(
            user_id=str(users["freelancer"].id),
            title="Payment released",
            message="Payment of 600 USDC was released to your wallet.",
            type="payment_released",
            is_read=False,
        ),
        Notification(
            user_id=str(users["freelancer"].id),
            title="Dispute opened",
            message="A dispute was opened on your 'Security audit report' milestone.",
            type="dispute_opened",
            is_read=False,
        ),
        Notification(
            user_id=str(users["freelancer2"].id),
            title="Project completed",
            message="All milestones released. Escrow completed.",
            type="escrow_completed",
            is_read=True,
        ),
        Notification(
            user_id=str(users["arb"].id),
            title="Dispute needs review",
            message="A new dispute is waiting for your resolution.",
            type="dispute_opened",
            is_read=False,
        ),
    ]
    for n in notifications:
        await n.insert()

    if verbose:
        print(f"  Created {len(notifications)} notifications")
    return notifications


async def create_blockchain_events(
    escrows: list[Escrow], verbose: bool = False
) -> list[BlockchainEvent]:
    """Events that mirror the seeded transactions — gives the indexer something to reconcile."""
    events = [
        BlockchainEvent(
            chain_id=settings.CHAIN_ID,
            contract_address=CONTRACT,
            transaction_hash="0x" + "a1" * 32,
            block_number=15_000_000,
            block_hash="0x" + "0a" * 32,
            log_index=0,
            event_name="EscrowFunded",
            event_data={"escrowId": 0, "amount": "2000_000_000"},
            processing_status="processed",
        ),
        BlockchainEvent(
            chain_id=settings.CHAIN_ID,
            contract_address=CONTRACT,
            transaction_hash="0x" + "a2" * 32,
            block_number=15_001_000,
            block_hash="0x" + "0b" * 32,
            log_index=0,
            event_name="PaymentReleased",
            event_data={"escrowId": 0, "milestoneIndex": 0, "amount": "600_000_000"},
            processing_status="processed",
        ),
        BlockchainEvent(
            chain_id=settings.CHAIN_ID,
            contract_address=CONTRACT,
            transaction_hash="0x" + "b1" * 32,
            block_number=15_002_000,
            block_hash="0x" + "0c" * 32,
            log_index=0,
            event_name="EscrowFunded",
            event_data={"escrowId": 1, "amount": "1400_000_000"},
            processing_status="processed",
        ),
        BlockchainEvent(
            chain_id=settings.CHAIN_ID,
            contract_address=CONTRACT,
            transaction_hash="0x" + "c1" * 32,
            block_number=15_003_000,
            block_hash="0x" + "0d" * 32,
            log_index=0,
            event_name="EscrowFunded",
            event_data={"escrowId": 2, "amount": "500_000_000"},
            processing_status="processed",
        ),
    ]
    for e in events:
        await e.insert()

    if verbose:
        print(f"  Created {len(events)} blockchain events")
    return events


async def seed(verbose: bool = False) -> None:
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    await init_beanie(
        database=client[settings.MONGODB_DB],
        document_models=[
            User, Wallet, Project, Proposal, Escrow, Milestone,
            Notification, Transaction, Dispute, BlockchainEvent, IndexerState,
        ],
    )
    try:
        print("Seeding database...")
        users = await create_users(verbose)
        await create_wallets(users, verbose)
        projects = await create_projects(users, verbose)
        await create_proposals(users, projects, verbose)
        escrows = await create_escrows(users, projects, verbose)
        milestones = await create_milestones(escrows, verbose)
        await create_disputes(users, escrows, milestones, verbose)
        await create_transactions(escrows, verbose)
        await create_notifications(users, verbose)
        await create_blockchain_events(escrows, verbose)
        print("\nSeed complete.")
        print("\nLog in with any of:")
        for email in ["client@test.com", "freelancer@test.com", "arb@test.com", "admin@test.com"]:
            print(f"  {email}  /  {PASSWORD}")
    finally:
        client.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed ChainEscrow database")
    parser.add_argument("--reset", action="store_true", help="Drop all documents first")
    parser.add_argument("--verbose", "-v", action="store_true", help="Print progress")
    args = parser.parse_args()

    if args.reset:
        async def _reset():
            client = AsyncIOMotorClient(settings.MONGODB_URL)
            await init_beanie(
                database=client[settings.MONGODB_DB],
                document_models=[
                    User, Wallet, Project, Proposal, Escrow, Milestone,
                    Notification, Transaction, Dispute, BlockchainEvent, IndexerState,
                ],
            )
            try:
                await reset_collections()
            finally:
                client.close()
        asyncio.run(_reset())

    asyncio.run(seed(verbose=args.verbose))


if __name__ == "__main__":
    main()