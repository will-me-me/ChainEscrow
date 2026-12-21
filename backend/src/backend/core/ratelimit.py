from slowapi import Limiter
from slowapi.util import get_remote_address

from backend.core.config import settings


def _client_ip(request) -> str:
    """Prefer X-Forwarded-For when behind a proxy, else remote address."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return get_remote_address(request)


limiter = Limiter(
    key_func=_client_ip,
    enabled=settings.RATELIMIT_ENABLED,
    storage_uri=settings.REDIS_URL,
    default_limits=["200/minute"],
)