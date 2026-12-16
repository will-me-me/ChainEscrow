from fastapi import APIRouter

from backend.api.v1 import auth, health, users, wallets, projects, proposals, escrows, milestones, transactions, notifications, disputes, admin

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(wallets.router)
api_router.include_router(projects.router)
api_router.include_router(proposals.router)
api_router.include_router(escrows.router)
api_router.include_router(milestones.router)
api_router.include_router(transactions.router)
api_router.include_router(notifications.router)
api_router.include_router(disputes.router)
api_router.include_router(admin.router)