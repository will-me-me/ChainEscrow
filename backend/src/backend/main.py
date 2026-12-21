from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api.v1.ws import router as ws_router
from backend.api.v1.router import api_router
from backend.core.config import settings
from backend.db.database import close_db, init_db
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler
from backend.core.ratelimit import limiter

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting up...")
    await init_db()
    print("Startup complete.")
    yield
    print("Shutting down...")
    await close_db()
    print("Shutdown complete.")


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)
app.include_router(ws_router)

@app.get("/")
async def root():
    return {"app": settings.APP_NAME, "env": settings.APP_ENV}