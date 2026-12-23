# ChainEscrow

> Decentralized freelance escrow on Base Sepolia. Funds are held in a
> Solidity smart contract and released milestone-by-milestone. No middlemen,
> no surprise non-payments.

[![CI](https://github.com/will-me-me/chainescrow/actions/workflows/ci.yml/badge.svg)](https://github.com/will-me-me/chainescrow/actions/workflows/ci.yml)

---

## Table of contents

- [What it is](#what-it-is)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Repository layout](#repository-layout)
- [Quick start](#quick-start)
- [Environment variables](#environment-variables)
- [Running the stack](#running-the-stack)
- [Deploying the contracts](#deploying-the-contracts)
- [Seeding test data](#seeding-test-data)
- [Testing](#testing)
- [API overview](#api-overview)
- [Key workflows](#key-workflows)
- [Security model](#security-model)
- [Operational features](#operational-features)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [License](#license)

---

## What it is

Traditional freelance marketplaces have well-known failure modes:

- Freelancers finish work and never get paid.
- Clients pay upfront and never receive the deliverable.
- Disputes take weeks to resolve through centralized support.
- Platform-controlled settlement means you can't audit anything.

ChainEscrow solves this by putting the money in **code**:

- Client creates a **project** with milestones and a budget.
- Freelancer submits a **proposal**; client **accepts** it.
- An **escrow** is created on-chain and the client **funds** it.
- Freelancer submits a milestone; client **approves**.
- The contract **releases** the milestone amount to the freelancer.
- If either party disagrees, an **arbitrator** resolves the dispute on-chain.

Every financial state change is a Base Sepolia transaction that anyone can
verify. The backend never holds funds — it only tracks metadata and
reflects on-chain state in MongoDB.

### Who it's for

| Role           | What they do                                                     |
| -------------- | ---------------------------------------------------------------- |
| **Client**     | Create projects, fund escrows, approve milestones, open disputes |
| **Freelancer** | Submit proposals, submit milestones, open disputes               |
| **Arbitrator** | Review disputes and call `resolveDispute` on-chain               |
| **Admin**      | Platform operations, reconciliation, user moderation             |

---

## Architecture

ChainEscrow is a **modular monolith** — one FastAPI backend, one Nuxt
frontend, one Solidity contract, plus Redis and MongoDB. It was designed
this way to avoid premature microservices, keep deployment trivial, and
allow extraction into separate services later if a real scaling need
appears.

```text
                      USERS
                        │
                        ▼
                 Nuxt 4 Frontend ────────► Wallet (MetaMask)
                        │                         │
                        ▼                         ▼
                     REST API                Base Sepolia
                        │                   ChainEscrow.sol
                        ▼                         │
                     FastAPI ◄───── Event Indexer ┘
                        │           (Celery beat)
             ┌──────────┼──────────┐
             ▼          ▼          ▼
          MongoDB     Redis    WebSockets
             │          │
             │     Celery worker
             │          │
             │     Notifications
             ▼
      Application data
```

### Two communication paths

**Path A — application layer** (no blockchain)

```text
Nuxt → FastAPI → MongoDB
```

Handles user accounts, projects, proposals, milestones, notifications —
anything that isn't a direct financial state change.

**Path B — financial layer**

```text
Wallet → ChainEscrow.sol → Events → Celery Indexer → MongoDB
```

Handles funding, payment release, dispute resolution. The frontend's
`confirm-funding` and `confirm-release` calls verify the transaction
receipt before updating MongoDB. The **indexer** catches anything the
frontend misses (browser closed, backend down, network hiccup).

### The two critical architectural rules

1. **The smart contract is the financial source of truth.**
   If MongoDB says an escrow has 500 USDC but the contract says 300,
   the contract wins. The reconciliation service enforces this.

2. **The backend never holds funds.**
   Every value movement is user-initiated via MetaMask. The backend
   can't withdraw, transfer, or modify balances. It can only verify
   that a transaction happened.

---

## Tech stack

| Layer                  | Technology                    | Version |
| ---------------------- | ----------------------------- | ------- |
| Frontend               | Nuxt                          | 4.x     |
| UI framework           | Vuetify                       | 3.x     |
| State management       | Pinia                         | 2.x     |
| Backend                | FastAPI                       | 0.115+  |
| Python package manager | uv                            | latest  |
| ODM                    | Beanie                        | 1.27+   |
| Database               | MongoDB                       | 7       |
| Cache / queue          | Redis                         | 7       |
| Blockchain             | Base Sepolia (chain ID 84532) | —       |
| Smart contracts        | Solidity                      | 0.8.24  |
| Contract tooling       | Foundry                       | latest  |
| Blockchain integration | Web3.py                       | 7.x     |
| Wallet integration     | MetaMask + viem               | —       |
| Background jobs        | Celery                        | 5.x     |
| Real-time              | FastAPI WebSockets            | —       |
| Containerization       | Docker + Docker Compose       | —       |
| Reverse proxy          | Nginx (production)            | —       |
| Testing                | Pytest + Foundry              | —       |
| Logging                | structlog (JSON)              | —       |
| Rate limiting          | slowapi (Redis-backed)        | —       |

---

## Repository layout

```text
chainescrow/
├── backend/                             # FastAPI service
│   ├── pyproject.toml                   # Python dependencies (uv)
│   ├── uv.lock                          # Locked dependency tree
│   ├── Dockerfile
│   ├── scripts/
│   │   └── seed.py                      # Dev data seeder
│   └── src/backend/
│       ├── main.py                      # FastAPI entry point + lifespan
│       ├── celery_app.py                # Celery config + beat schedule
│       ├── core/
│       │   ├── config.py                # pydantic-settings + validator
│       │   ├── security.py              # JWT + password hashing
│       │   ├── logging.py               # structlog configuration
│       │   ├── middleware.py            # request ID + security headers
│       │   ├── limiter.py               # slowapi rate limiter
│       │   └── paths.py                 # module-relative path helpers
│       ├── db/
│       │   └── database.py              # Beanie init, get_client
│       ├── models/                      # Beanie documents
│       │   ├── user.py
│       │   ├── wallet.py
│       │   ├── project.py
│       │   ├── proposal.py
│       │   ├── escrow.py
│       │   ├── milestone.py
│       │   ├── dispute.py
│       │   ├── transaction.py
│       │   ├── notification.py
│       │   ├── blockchain_event.py
│       │   └── indexer_state.py
│       ├── schemas/                     # Pydantic request/response
│       ├── services/                    # Business logic
│       │   ├── auth_service.py
│       │   ├── wallet_service.py
│       │   ├── project_service.py
│       │   ├── escrow_service.py
│       │   ├── milestone_service.py
│       │   ├── dispute_service.py
│       │   ├── notification_service.py
│       │   ├── indexer_service.py
│       │   └── reconciliation_service.py
│       ├── api/
│       │   ├── v1/                      # Versioned REST routers
│       │   │   ├── router.py            # composition root
│       │   │   ├── auth.py
│       │   │   ├── users.py
│       │   │   ├── wallets.py
│       │   │   ├── projects.py
│       │   │   ├── proposals.py
│       │   │   ├── escrows.py
│       │   │   ├── milestones.py
│       │   │   ├── disputes.py
│       │   │   ├── transactions.py
│       │   │   ├── notifications.py
│       │   │   ├── admin.py
│       │   │   ├── health.py
│       │   │   ├── deps.py              # auth deps, arbitrator guard
│       │   │   └── ws.py                # /ws/notifications
│       │   └── health.py                # (legacy — under v1)
│       ├── contracts/
│       │   └── chain_escrow_abi.json
│       └── tasks/
│           └── indexer.py               # Celery sync task
├── frontend/                            # Nuxt 4 app
│   ├── package.json
│   ├── nuxt.config.ts                   # Vuetify theme, runtimeConfig
│   ├── Dockerfile
│   ├── app.vue
│   ├── assets/
│   │   ├── css/main.css                 # design tokens, gradients
│   │   └── vuetify-settings.scss
│   ├── layouts/
│   │   └── default.vue                  # nav, bell, footer
│   ├── middleware/
│   │   ├── auth.ts                      # requires accessToken
│   │   └── arbitrator.ts                # requires role
│   ├── composables/
│   │   ├── useApi.ts                    # fetch + retry
│   │   ├── useContract.ts               # MetaMask + viem encode
│   │   └── useNotifications.ts          # WS + REST bell
│   ├── stores/
│   │   ├── auth.ts
│   │   ├── wallet.ts
│   │   ├── projects.ts
│   │   ├── proposals.ts
│   │   ├── escrows.ts
│   │   └── disputes.ts
│   ├── pages/
│   │   ├── index.vue                    # landing
│   │   ├── login.vue
│   │   ├── register.vue
│   │   ├── dashboard.vue                # role-aware
│   │   ├── projects/
│   │   │   ├── index.vue
│   │   │   ├── new.vue
│   │   │   └── [id].vue
│   │   ├── escrows/
│   │   │   ├── create.vue
│   │   │   └── [id].vue
│   │   ├── disputes/
│   │   │   ├── index.vue
│   │   │   └── [id].vue
│   │   └── admin/
│   │       ├── index.vue
│   │       └── reconciliation.vue
│   └── public/
├── contracts/                           # Foundry project
│   ├── foundry.toml
│   ├── remappings.txt
│   ├── src/
│   │   ├── ChainEscrow.sol              # escrow + dispute logic
│   │   └── MockUSDC.sol                 # test USDC token
│   ├── test/
│   ├── script/
│   └── lib/                             # git-ignored (OpenZeppelin)
├── docs/
│   ├── SRS.md                           # Product + system requirements
│   └── AUDIT.md                         # Audit preparation
├── .github/
│   └── workflows/
│       └── ci.yml                       # lint + pytest + forge test
├── docker-compose.yml                   # mongo, redis, backend, celery, frontend, foundry
├── .env.example                         # env template
├── .gitignore
└── README.md                            # this file
```

---

## Quick start

**Prerequisites:**

- Docker and Docker Compose
- MetaMask (or any EIP-1193 wallet)
- Foundry (only if you want to compile/deploy contracts locally) —
  installed via `foundryup`, or use the `foundry` service in Compose
- A funded Base Sepolia test wallet (for deployment — see below)

**First boot:**

```bash
# 1. Clone the repo
git clone <your-org>/chainescrow.git
cd chainescrow

# 2. Copy env template and edit
cp .env.example .env

# 3. Bring up the stack
docker compose up --build
```

Once running:

| URL                                             | What                         |
| ----------------------------------------------- | ---------------------------- |
| `http://localhost:3000`                         | Frontend                     |
| `http://localhost:8000/docs`                    | FastAPI Swagger              |
| `http://localhost:8000/api/v1/health/liveness`  | Liveness probe               |
| `http://localhost:8000/api/v1/health/readiness` | Readiness probe (DB + Redis) |

You need to seed the database before logging in (there are no users
on a fresh install). See [Seeding test data](#seeding-test-data).

---

## Environment variables

All configuration is loaded from .env at the repo root.

### Required for the backend

| Variable      | Example                   | Purpose                                                              |
| ------------- | ------------------------- | -------------------------------------------------------------------- |
| `SECRET_KEY`  | `<32+ random chars>`      | JWT signing key. Fails startup in production if left as dev default. |
| `APP_ENV`     | development or production | Enforces SECRET_KEY validation                                       |
| `MONGODB_URL` | `mongodb://mongo:27017`   | Mongo connection (overridden by Compose)                             |
| `MONGODB_DB`  | chainescrow               | Database name                                                        |
| `REDIS_URL`   | `redis://redis:6379/0`    | Cache, rate limit, Celery broker                                     |

### Blockchain

| Variable                  | Example                    | Purpose                       |
| ------------------------- | -------------------------- | ----------------------------- |
| `CHAIN_ID`                | 84532                      | Base Sepolia                  |
| `RPC_URL`                 | `https://sepolia.base.org` | Public RPC endpoint           |
| `ESCROW_CONTRACT_ADDRESS` | `0x...`                    | Deployed ChainEscrow          |
| `ARBITRATOR_WALLET`       | `0x...`                    | Designated arbitrator address |
| `MOCK_USDC`               | `0x...`                    | Mock USDC token address       |

### Frontend (NUXT*PUBLIC*\*)

| Variable                      | Example                        | Purpose                     |
| ----------------------------- | ------------------------------ | --------------------------- |
| `NUXT_PUBLIC_API_BASE`        | `http://localhost:8000/api/v1` | Backend base URL            |
| `NUXT_PUBLIC_CHAIN_ID`        | 84532                          | Expected chain              |
| `NUXT_PUBLIC_ESCROW_CONTRACT` | `0x...`                        | Contract address (mirrored) |
| `NUXT_PUBLIC_MOCK_USDC`       | `0x...`                        | Token address (mirrored)    |

### Optional tuning

| Variable                      | Default                     | Purpose                                |
| ----------------------------- | --------------------------- | -------------------------------------- |
| `RATELIMIT_ENABLED`           | true                        | Toggle rate limiting (false for tests) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 30                          | JWT lifetime                           |
| `REFRESH_TOKEN_EXPIRE_DAYS`   | 7                           | Refresh token lifetime                 |
| `CORS_ORIGINS`                | `["http://localhost:3000"]` | Allowed origins                        |

### Two gotchas

- .env is plain KEY=value, not Python. No : bool = True, no quotes
  unless the value contains spaces.
- MONGODB_URL and REDIS_URL should be set for host runs as
  localhost, and Compose overrides them to mongo/redis inside
  containers. Leave them out of .env if you want the default behavior to
  work for both paths.

---

## Running the stack

### Normal operation

```bash
docker compose up -d
```

Starts 6 services:

| Service       | Port  | Purpose                     |
| ------------- | ----- | --------------------------- |
| mongo         | 27017 | Database                    |
| redis         | 6379  | Cache + broker              |
| backend       | 8000  | FastAPI                     |
| celery-worker | —     | Runs indexer task           |
| celery-beat   | —     | Schedules indexer every 15s |
| frontend      | 3000  | Nuxt dev server             |

### Watching logs

```bash
# Everything
docker compose logs -f

# Backend only
docker compose logs -f backend

# Celery worker (see the indexer tick)
docker compose logs -f celery-worker celery-beat
```

### Restarting after edits

- .py, .ts, .vue edits — auto-reload (uvicorn --reload, Nuxt HMR).
  No restart needed. Browser hard-refresh if in doubt.
- pyproject.toml / package.json / Dockerfile — rebuild:

```bash
docker compose build backend   # or frontend
docker compose up -d backend
```

.env changes — restart to pick them up:

```bash
docker compose restart backend celery-worker celery-beat
```

Celery tasks or beat schedule — worker doesn't auto-reload:

```bash
docker compose restart celery-worker celery-beat
```

### Stopping

```bash
docker compose down          # stop containers, keep volumes
docker compose down -v       # stop AND wipe MongoDB (careful!)
```

> [!WARNING]
> Never use -v unless you intend to lose all data. It's the fastest way
> to end up with stale JWTs pointing at deleted users.

---

## Deploying the contracts

Contracts live in contracts/. The stack's foundry service (profile-gated)
gives you forge without installing anything on the host.

### 1. Build

```bash
docker compose --profile contracts run --rm foundry build
```

### 2. Get a deployer wallet

Either export from MetaMask, or generate a fresh one:

```bash
docker compose --profile contracts run --rm --entrypoint cast foundry wallet new
```

Output gives you an address and a private key. Save the private key to
your shell:

```bash
export PRIVATE_KEY=0x...
```

Fund the address with Base Sepolia ETH from a faucet
([Coinbase Developer Platform](https://portal.cdp.coinbase.com/products/faucet)
or [Alchemy](https://www.alchemy.com/faucets/base-sepolia)).

### 3. Deploy ChainEscrow

```bash
docker compose --profile contracts run --rm foundry create \
  src/ChainEscrow.sol:ChainEscrow \
  --rpc-url https://sepolia.base.org \
  --private-key $PRIVATE_KEY \
  --broadcast
```

Copy the printed Deployed to: address into .env:

```env
ESCROW_CONTRACT_ADDRESS=0x...
NUXT_PUBLIC_ESCROW_CONTRACT=0x...
```

### 4. Deploy MockUSDC (for local testing)

```bash
docker compose --profile contracts run --rm foundry create \
  src/MockUSDC.sol:MockUSDC \
  --rpc-url https://sepolia.base.org \
  --private-key $PRIVATE_KEY \
  --broadcast
```

The MockUSDC constructor mints 1M USDC to the deployer — you're immediately
able to fund test escrows. Copy the address:

```env
MOCK_USDC=0x...
NUXT_PUBLIC_MOCK_USDC=0x...
```

### 5. Set the arbitrator wallet

```env
ARBITRATOR_WALLET=0x...
```

For local testing, you can reuse the deployer address. For a cleaner setup,
generate a dedicated arbitrator wallet with cast wallet new and set the
env var to that address. Then register a user with role arbitrator and
link that wallet via the UI.

> [!IMPORTANT]
> Important: the arbitrator is set per escrow at creation time in
> the contract. Changing ARBITRATOR_WALLET only affects new escrows.
> Existing escrows keep whatever arbitrator they were created with.

### 6. Restart the backend

```bash
docker compose restart backend frontend celery-worker celery-beat
```

---

## Seeding test data

The seed script creates a complete, internally-consistent dataset — users,
wallets, projects, proposals, escrows, milestones, disputes, transactions,
notifications, and blockchain events.

### Run it

```bash
docker compose exec backend python scripts/seed.py --reset --verbose
```

- --reset wipes all collections first (recommended for a clean state)
- --verbose prints progress per collection

Expected output:

```text
Seeding database...
  Created 5 users
  Created 5 wallets
  Created 4 projects
  Created 5 proposals
  Created 3 escrows
  Created 7 milestones
  Created 1 disputes
  Created 6 transactions
  Created 6 notifications
  Created 4 blockchain events

Seed complete.

Log in with any of:
  client@test.com  /  supersecret123
  freelancer@test.com  /  supersecret123
  arb@test.com  /  supersecret123
  admin@test.com  /  supersecret123
```

### What you get

| Collection        | Count | What's in it                                         |
| ----------------- | ----- | ---------------------------------------------------- |
| users             | 5     | client, 2 freelancers, arbitrator, admin             |
| wallets           | 5     | fake addresses (no real on-chain presence)           |
| projects          | 4     | 2 open, 1 in progress, 1 completed                   |
| proposals         | 5     | accepted, pending, rejected                          |
| escrows           | 3     | active (3 milestones), disputed (2), completed (2)   |
| milestones        | 7     | released / submitted / approved / pending / disputed |
| disputes          | 1     | open audit dispute with evidence URL                 |
| transactions      | 6     | funding + release history                            |
| notifications     | 6     | mix of read/unread per user                          |
| blockchain_events | 4     | fake events for reconciliation demo                  |

### Verify counts

```bash
docker compose exec mongo mongosh chainescrow --quiet --eval '
  print("users:",         db.users.countDocuments());
  print("wallets:",       db.wallets.countDocuments());
  print("projects:",      db.projects.countDocuments());
  print("proposals:",     db.proposals.countDocuments());
  print("escrows:",       db.escrows.countDocuments());
  print("milestones:",    db.milestones.countDocuments());
  print("disputes:",      db.disputes.countDocuments());
  print("transactions:",  db.transactions.countDocuments());
  print("notifications:", db.notifications.countDocuments());
  print("events:",        db.blockchain_events.countDocuments());
'
```

Expected: 5 / 5 / 4 / 5 / 3 / 7 / 1 / 6 / 6 / 4

### Wipe without re-seeding

```bash
docker compose exec backend python -c "
import asyncio
from backend.db.database import init_db
from backend.models.user import User
from backend.models.wallet import Wallet
from backend.models.project import Project
from backend.models.proposal import Proposal
from backend.models.escrow import Escrow
from backend.models.milestone import Milestone
from backend.models.notification import Notification
from backend.models.transaction import Transaction
from backend.models.dispute import Dispute
from backend.models.blockchain_event import BlockchainEvent
from backend.models.indexer_state import IndexerState

async def run():
    await init_db()
    for m in [Notification, Transaction, Dispute, Milestone, Escrow,
              Proposal, Project, Wallet, User, BlockchainEvent, IndexerState]:
        await m.delete_all()
    print('wiped all')

asyncio.run(run())
"
```

### Two caveats about the seeded data

- Wallets are fake addresses. Any operation that would call MetaMask
  (funding, submitting, approving, releasing, resolving) will fail if
  attempted as a seeded user — the seed creates the DB state but doesn't
  correspond to real chain state.
- Reconciliation will report "drifted" for the seeded escrows — because
  the onchain_escrow_id values (0, 1, 2) don't correspond to any escrow
  on the actual deployed contract. That's expected and correct: the
  reconciliation service is doing its job by flagging the mismatch.

---

## Testing

### Backend

```bash
cd backend
uv run pytest -q
```

Tests run against the ephemeral mongo and redis services — the
docker-compose.yml already wires them for local development.

### Contracts

```bash
cd contracts
forge test -vvv
```

Or via the Compose foundry profile:

```bash
docker compose --profile contracts run --rm foundry test -vvv
```

### CI

.github/workflows/ci.yml runs on every push:

- Ruff lint on backend/src
- Pytest with ephemeral mongo + redis
- Foundry build + test with caching

### Manual verification — quick smoke test

```bash
# Backend up?
curl -s localhost:8000/api/v1/health/liveness | python3 -m json.tool
# → {"status": "up"}

# Dependencies healthy?
curl -s localhost:8000/api/v1/health/readiness | python3 -m json.tool
# → {"status": "ready", "checks": {"mongodb": "healthy", "redis": "healthy"}}

# Rate limiting working? (6th request should be 429)
for i in 1 2 3 4 5 6; do
  curl -s -o /dev/null -w "%{http_code}\n" -X POST localhost:8000/api/v1/auth/login \
    -H 'Content-Type: application/json' \
    -d '{"email":"x@x.com","password":"wrongpass"}'
done
# → 401 401 401 401 401 429

# Request ID propagated?
curl -si localhost:8000/api/v1/health/liveness | grep -i x-request-id
# → x-request-id: <uuid>
```

---

## API overview

All REST endpoints are under /api/v1. Full Swagger at /docs.

### Auth

| Method | Path             | Auth | Rate limit |
| ------ | ---------------- | ---- | ---------- |
| POST   | `/auth/register` | —    | 3/min      |
| POST   | `/auth/login`    | —    | 5/min      |
| POST   | `/auth/refresh`  | —    | 200/min    |

### Users & wallets

| Method | Path              | Auth   | Notes                     |
| ------ | ----------------- | ------ | ------------------------- |
| GET    | `/users/me`       | Bearer | Current user              |
| POST   | `/wallets/nonce`  | —      | 10/min; SIWE step 1       |
| POST   | `/wallets/verify` | Bearer | SIWE step 2 — link wallet |

### Projects & proposals

| Method | Path                       | Notes                           |
| ------ | -------------------------- | ------------------------------- |
| POST   | `/projects`                | Client-only (role checked)      |
| GET    | `/projects`                | Public list (open only)         |
| GET    | `/projects/mine`           | Caller's projects               |
| GET    | `/projects/mine/proposals` | Caller's proposals (freelancer) |
| GET    | `/projects/{id}`           | Detail                          |
| POST   | `/projects/{id}/proposals` | Freelancer submits              |
| GET    | `/projects/{id}/proposals` | List proposals for a project    |
| PATCH  | `/proposals/{id}/accept`   | Client accepts                  |

### Escrows & milestones

| Method | Path                               | Notes                                  |
| ------ | ---------------------------------- | -------------------------------------- |
| POST   | `/escrows`                         | Create metadata from accepted proposal |
| POST   | `/escrows/{id}/confirm-funding`    | Verify on-chain funding                |
| GET    | `/escrows/{id}`                    | Detail                                 |
| GET    | `/escrows/{id}/milestones`         | Milestone list                         |
| GET    | `/escrows/{id}/parties`            | Client/freelancer/arbitrator addresses |
| POST   | `/milestones/{id}/submit`          | Freelancer                             |
| POST   | `/milestones/{id}/approve`         | Client                                 |
| POST   | `/milestones/{id}/confirm-release` | Verify release                         |

### Disputes

| Method | Path                      | Notes                                |
| ------ | ------------------------- | ------------------------------------ |
| POST   | `/disputes`               | Either party opens                   |
| GET    | `/disputes`               | List (any authenticated user)        |
| GET    | `/disputes/{id}`          | Detail                               |
| POST   | `/disputes/{id}/evidence` | Escrow parties only                  |
| POST   | `/disputes/{id}/resolve`  | Arbitrator only (require_arbitrator) |

### Notifications & transactions

| Method | Path                       | Notes                     |
| ------ | -------------------------- | ------------------------- |
| GET    | `/notifications`           | List with pagination      |
| PATCH  | `/notifications/{id}/read` | Mark read                 |
| PATCH  | `/notifications/read-all`  | Mark all read             |
| GET    | `/transactions`            | Filterable by ?escrow_id= |
| GET    | `/transactions/{hash}`     | Single tx                 |

### Admin (arbitrator/admin role required)

| Method | Path                             | Notes                           |
| ------ | -------------------------------- | ------------------------------- |
| GET    | `/admin/reconciliation`          | Verify all non-terminal escrows |
| GET    | `/admin/reconciliation/{id}`     | Verify one                      |
| POST   | `/admin/reconciliation/{id}/fix` | Force-sync to chain state       |

### WebSocket

GET /ws/notifications?token=<access_token> — receives real-time events
when a notification is created for the connected user. Auth is via query
param (the browser WebSocket API cannot send headers).

---

## Key workflows

### Hiring flow

```text
CLIENT            FREELANCER         SMART CONTRACT
  │                    │                    │
  │ create project     │                    │
  ├───────────────────►│                    │
  │                    │ submit proposal    │
  │◄───────────────────┤                    │
  │ accept proposal    │                    │
  ├───────────────────►│                    │
  │ approve + fund ────────────────────────►│
  │                    │                    │ escrow funded
  │                    │◄───────────────────┤
  │                    │                    │
```

### Milestone payment

```text
FREELANCER          CLIENT            CONTRACT
   │                   │                  │
   │ submitMilestone   │                  │
   ├───────────────────┼─────────────────►│
   │                   │ approveMilestone │
   │                   ├─────────────────►│
   │                   │                  │
   │                   │ releasePayment   │
   │                   ├─────────────────►│
   │◄──────────────────┼──────────────────┤ USDC transferred
   │                   │                  │
```

### Dispute resolution

```text
PARTY A         PARTY B         ARBITRATOR        CONTRACT
   │               │                 │               │
   │ openDispute   │                 │               │
   ├───────────────┼─────────────────┼──────────────►│
   │               │                 │               │ funds frozen
   │               │ evidence...     │               │
   │               │◄───────────────►│               │
   │               │                 │ resolveDispute│
   │               │                 ├──────────────►│
   │               │                 │               │ funds released
   │◄──────────────┼─────────────────┼───────────────┤
   │               │                 │               │
```

---

## Security model

### What the contract enforces

- Only the client can fund an escrow or approve a milestone.
- Only the freelancer can submit milestones.
- Only the arbitrator can resolve disputes.
- One-time release — releasePayment reverts if the milestone status
  isn't Approved.
- Dispute protection — a milestone in Disputed status can only be
  moved by resolveDispute, never by the normal payment path.
- Reentrancy protection — ReentrancyGuard on every state-changing
  function that transfers funds.
- Safe token transfers — OpenZeppelin's SafeERC20 for all
  transfer/transferFrom calls.
- Milestone sum check — createEscrow requires the sum of milestone
  amounts to equal totalAmount.

### What the backend enforces

- JWT authentication — all write endpoints require a valid Bearer token.
- Role-based access — client vs freelancer vs arbitrator checked at the
  service layer (arbitrator also enforced via require_arbitrator dependency).
- Wallet ownership — SIWE signature verification before linking.
- On-chain verification — confirm-funding and confirm-release both
  wait for the transaction receipt and check receipt.status == 1 before
  updating MongoDB.
- Reconciliation — verify_all compares the DB's escrow status,
  milestone amounts, and milestone statuses against on-chain state.
  Mismatches are reported in the admin dashboard.

### What's out of scope for the MVP

- Centralized arbitrator — single designated address per escrow.
  Decentralized arbitration / DAO governance is deferred.
- Dispute evidence storage — URLs only (no IPFS or S3 integration yet).
- Deeper reorg handling — the indexer tracks CONFIRMATIONS = 6.
  Deeper reorgs require manual reconciliation.
- Fiat ramps — crypto-only.

See [docs/AUDIT.md](docs/AUDIT.md) for the full audit prep document.

---

## Operational features

### Structured logging

Every request emits a JSON log line with request_id, method, path,
status_code, duration_ms. The X-Request-ID header is returned to the
client and can be used to correlate across services.

```bash
docker compose logs backend | grep request_completed | head -5
```

### Rate limiting

Auth and nonce endpoints are rate-limited via slowapi backed by Redis:

- /auth/login — 5/min per IP
- /auth/register — 3/min per IP
- /wallets/nonce — 10/min per IP

Clients behind a proxy: the limiter reads X-Forwarded-For if present.

### Health probes

- GET /api/v1/health/liveness — process-only, no dependency checks.
  Returns 200 {"status": "up"} as long as the process is alive.
- GET /api/v1/health/readiness — pings MongoDB and Redis. Returns
  503 {"status": "unhealthy", ...} when either is unreachable.

### Celery indexer

The sync_escrow_events task runs every 15 seconds via Celery beat:

- Reads IndexerState.last_processed_block
- Fetches contract logs from last_processed_block + 1 to head - 6
- Deduplicates events by (chain_id, tx_hash, log_index) (unique index)
- Applies each event to MongoDB state (idempotent — frontend confirms
  already-processed events are skipped)
- Updates IndexerState with the new cursor and recent block hashes

Reorg detection: the service stores the last 64 block hashes and compares
them against the chain on each tick. Mismatches trigger a rollback to the
common ancestor and re-scan from there.

### Config validation

Settings in core/config.py has a @model_validator that fails fast if
APP_ENV=production and SECRET_KEY is the dev default or shorter than
32 characters. This prevents deploying with a known signing key.

---

## Troubleshooting

### RATELIMIT_ENABLED: Input should be a valid boolean

You put RATELIMIT_ENABLED: bool = True in .env. That's Python syntax,
not .env syntax. Change to RATELIMIT_ENABLED=true or remove the line
(the default is True).

### ModuleNotFoundError: No module named 'slowapi'

uv add slowapi was run but the Docker image wasn't rebuilt. Run:

```bash
docker compose build backend
docker compose up -d backend
```

### No "request" or "websocket" argument on function

A @limiter.limit(...) decorator was applied to an endpoint that doesn't
accept request: Request in its signature. slowapi needs that parameter
to extract the client IP. Add it to the function signature.

### ImportError: cannot import name 'get_client' from 'backend.db.database'

The readiness probe imports get_client — add it to database.py:

```python
def get_client() -> AsyncIOMotorClient:
    if _client is None:
        raise RuntimeError("Database not initialized")
    return _client
```

### POST /wallets/verify returns 401 Signature does not match wallet address

The backend recovered a different address than what you claimed. Two common
causes:

- MetaMask signed with a different account than eth_accounts reported.
  Check the account shown in the MetaMask popup when signing. If it doesn't
  match the address in the request body, switch accounts in MetaMask and
  retry.
- You signed a stale nonce — the frontend signed an old nonce but Redis
  holds a newer one (a second /wallets/nonce call overwrote it). The fix
  is to always call eth_requestAccounts right before signing and
  fetch a fresh nonce immediately before that.

To diagnose: recover the signature locally and compare against the expected
address:

```bash
docker compose exec backend python -c "
from eth_account import Account
from eth_account.messages import encode_defunct
nonce = '<the nonce from Redis>'
sig = '<the signature from the failed request>'
print('Recovered:', Account.recover_message(encode_defunct(text=nonce), signature=sig))
"
```

Compare with eth_accounts[0]. If different, MetaMask signed with a
different account than expected.

### /projects/mine returns []

Two likely causes:

- Beanie's Link.ref.id filter doesn't match DBRef-typed links. The
  generated query is {"client.ref.id": ...} but MongoDB stores DBRefs
  with $ref / $id. Fix: use {"client.$id": user.id} dict form.
  Also drop fetch_links=True from list queries, and use
  .sort([("created_at", -1)]) instead of .sort(-Model.created_at).
- Duplicate user — you logged in as one client@test.com but the
  projects point to a different one (from a previous seed). Check:

```bash
docker compose exec mongo mongosh chainescrow --quiet --eval '
  db.users.find({email: "client@test.com"}).forEach(u =>
    print(u._id.toString())
  );
'
```

If more than one ID prints, wipe and re-seed.

### Reconciliation page crashes on r.escrow_id.slice or r.discrepancies.length

The backend returns {ok: false, error} without those fields on error
paths. Fix: the reconciliation service should always return a consistent
shape {escrow_id, onchain_id, ok, discrepancies, error, checked_at}.
Alternatively, guard with r.discrepancies?.length and
r.escrow_id ? r.escrow_id.slice(0, 8) : '—'.

### Seeded escrows show "drifted" on reconciliation

Expected. The seeded escrows have onchain_escrow_id 0, 1, 2 — but no
escrow with those IDs exists on the deployed contract. The reconciliation
service correctly flags the mismatch. Real escrows (created through the
UI) would show synced.

### docker compose down -v wiped the DB, now JWTs return 401

The -v flag deletes the mongo_data volume — every user is gone. Any
JWT from before the wipe points at a deleted user. Fix: log out and log
in again (fresh token for a fresh user). Or avoid -v unless you truly
intend to lose data.

### forge: command not found on Ubuntu 20.04

Foundry dropped Ubuntu 20.04 support in v1.1.0 (GLIBC 2.35+ requirement).
Options:

- Use the Compose service: docker compose --profile contracts run --rm foundry <cmd>
- Install an older Foundry: foundryup -i v1.0.0 (still uses the newer binary)
- Upgrade the OS to Ubuntu 22.04+

The Compose path is recommended — no host install, same tooling as
forge on a newer OS.

### forge create fails with gas required exceeds allowance (0)

The deployer wallet has no Base Sepolia ETH. Fund it from a faucet:

```bash
docker compose --profile contracts run --rm --entrypoint cast foundry \
  balance 0xYOUR_ADDRESS --rpc-url https://sepolia.base.org
```

A non-zero wei balance means you're ready. Zero means fund it first.

---

## Roadmap

### Done (Phase 1–7 + seeding)

- ✅ Auth (JWT) + registration
- ✅ SIWE wallet linking
- ✅ Projects + proposals CRUD
- ✅ Multi-milestone escrow creation
- ✅ Milestone submission + approval + release (with on-chain verification)
- ✅ Dispute flow with arbitrator resolution
- ✅ WebSocket notifications
- ✅ Celery indexer with reorg handling
- ✅ Reconciliation service + admin dashboard
- ✅ Rate limiting, structured logging, health probes, CI
- ✅ Seed script for local development

### Next

- SIWE re-test — with the eth_requestAccounts fix in
  wallet.ts, the sign-and-verify flow should work end-to-end
  (parked while we built the rest of the app)
- Public profile pages — /users/{id} with history and stats (FR-005)
- Profile settings — edit bio, skills, portfolio, hourly rate
- Project search & filters — by skills, budget range, deadline
- Dispute evidence on IPFS — replace URL-only storage
- Decentralized arbitration — replace the single-arbitrator model
- Multi-chain support — deploy contracts to additional EVM networks
- Nginx reverse proxy — for production deployment
- Audit — external review before mainnet deployment

---

## License

MIT — see LICENSE for details.

---

## Contact

- Issues: [github.com/will-me-me/chainescrow/issues](https://github.com/will-me-me/chainescrow/issues)
- Docs: see docs/SRS.md (full requirements) and docs/AUDIT.md (audit prep)
