from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from backend.core.security import decode_token
from backend.models.user import User
from backend.services.notification_service import register, unregister

router = APIRouter()


@router.websocket("/ws/notifications")
async def notifications_ws(websocket: WebSocket, token: str = Query(...)):
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            await websocket.close(code=1008)
            return
        user = await User.get(payload["sub"])
        if not user or not user.is_active:
            await websocket.close(code=1008)
            return
    except Exception:
        await websocket.close(code=1008)
        return

    await register(str(user.id), websocket)
    try:
        while True:
            # Keep connection alive; client doesn't need to send anything
            await websocket.receive_text()
    except WebSocketDisconnect:
        unregister(str(user.id), websocket)