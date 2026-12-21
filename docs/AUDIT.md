# ChainEscrow — Security Audit Preparation

## Scope

- `contracts/src/ChainEscrow.sol` — escrow logic, fund custody, dispute resolution
- `backend/src/backend/services/` — wallet verification, escrow/milestone state transitions
- `backend/src/backend/api/v1/` — auth, wallets, escrows, milestones, disputes

## Architecture

See `docs/SRS.md` for the full system design. Key properties:

- **Smart contract is the financial source of truth.** MongoDB is a derived view.
- **Backend never holds funds.** All value movement is user-initiated via MetaMask.
- **Arbitrator is a single designated address** (MVP; decentralized arbitration deferred).

## Trust model

| Actor      | Can                                                   | Cannot                                       |
| ---------- | ----------------------------------------------------- | -------------------------------------------- |
| Client     | Create escrow, fund, approve milestones, open dispute | Release funds unilaterally                   |
| Freelancer | Submit milestones, open dispute                       | Release funds, refund                        |
| Arbitrator | Resolve disputes (release or refund)                  | Modify milestones, withdraw outside disputes |
| Backend    | Read chain, update MongoDB metadata                   | Move funds, sign user transactions           |

## Known limitations (MVP)

- Single arbitrator — centralization risk. Mitigation: arbitrator address is set per-escrow at creation.
- No reorg handling beyond 6 confirmations in the indexer. Deeper reorgs would require manual reconciliation.
- Evidence in disputes is URL-based (no file storage). Integrity depends on the URL host.
- `ARBITRATOR_WALLET` in `.env` is the deployer address by default — should be rotated to a dedicated key.

## Test coverage

- `contracts/test/` — Foundry unit tests (run `forge test`)
- `backend/tests/` — Pytest integration tests (run `uv run pytest`)
- CI runs both on every push (`.github/workflows/ci.yml`)

## Static analysis

Run before audit:

```bash
cd contracts && forge build && slither .
cd backend && uv run ruff check src/
```
