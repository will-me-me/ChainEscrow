from collections import defaultdict

from fastapi import WebSocket

# In-memory connection registry; use Redis pub/sub for multi-worker deployments
_connections: dict[str, list[WebSocket]] = defaultdict(list)


async def register(user_id: str, ws: WebSocket):
    await ws.accept()
    _connections[user_id].append(ws)


def unregister(user_id: str, ws: WebSocket):
    if ws in _connections[user_id]:
        _connections[user_id].remove(ws)


async def notify_user(user_id: str, title: str, message: str, type_: str, ref_id: str):
    """Push a notification to all live sockets for this user, and persist it."""
    from backend.models.notification import Notification

    # Persist for offline users
    notif = Notification(
        user_id=user_id, title=title, message=message, type=type_, reference_id=ref_id
    )
    await notif.insert()

    # Push to live sockets
    payload = {
        "id": str(notif.id),
        "title": title,
        "message": message,
        "type": type_,
        "reference_id": ref_id,
    }
    for ws in list(_connections.get(user_id, [])):
        try:
            await ws.send_json(payload)
        except Exception:
            unregister(user_id, ws)