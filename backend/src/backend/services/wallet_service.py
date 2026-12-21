import secrets
import time

import redis.asyncio as aioredis
from eth_account.messages import encode_defunct
from fastapi import HTTPException, status
from web3 import Web3

from backend.core.config import settings
from backend.models.user import User
from backend.models.wallet import Wallet

_redis: aioredis.Redis | None = None


def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis


NONCE_TTL = 300  # 5 minutes
NONCE_PREFIX = "siwe:nonce:"


class WalletService:
    @staticmethod
    async def generate_nonce(address: str) -> str:
        address = address.lower()
        nonce = secrets.token_hex(16)
        r = get_redis()
        await r.setex(f"{NONCE_PREFIX}{address}", NONCE_TTL, nonce)
        return nonce

    @staticmethod
    async def verify_and_link(
        user: User, address: str, signature: str
    ) -> Wallet:
        address = address.lower()
        r = get_redis()
        nonce = await r.get(f"{NONCE_PREFIX}{address}")
        if not nonce:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Nonce expired or not found. Request a new one.",
            )

        message = encode_defunct(text=nonce)
        try:
            recovered = Web3().eth.account.recover_message(
                message, signature=signature
            ).lower()
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid signature format",
            )
        print(f"[verify] recovered={recovered!r}")
        print(f"[verify] address={address!r}")
        if recovered != address:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Signature does not match wallet address",
            )
        print(f"[verify] address_in={address!r}")
        print(f"[verify] nonce_from_redis={nonce!r}")
        print(f"[verify] signature={signature!r} (len={len(signature)})")
        print(f"[verify] recovered={recovered!r}")
        print(f"[verify] equal={recovered == address}")

        # Consume the nonce — prevents replay [citation:1]
        await r.delete(f"{NONCE_PREFIX}{address}")

        existing = await Wallet.find_one(
            Wallet.address == address, Wallet.chain_id == settings.CHAIN_ID
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This wallet is already linked to an account",
            )

        wallet = Wallet(user=user, address=address, chain_id=settings.CHAIN_ID)
        await wallet.insert()
        return wallet