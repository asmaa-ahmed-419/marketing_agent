# app/ws_manager.py
"""
WebSocket connection manager — one "room" per campaign.
The pipeline broadcasts events here; clients subscribe by campaign_id.

Event types:
  post_created   – new post text was written
  image_done     – image finished generating
  image_failed   – image generation failed
  category_done  – all posts + images for a category are ready
"""

import logging
from typing import Dict, List

from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class WebSocketManager:
    def __init__(self):
        self._rooms: Dict[str, List[WebSocket]] = {}

    async def connect(self, campaign_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self._rooms.setdefault(campaign_id, []).append(ws)
        logger.info(f"[ws] client connected  → campaign {campaign_id}")

    def disconnect(self, campaign_id: str, ws: WebSocket) -> None:
        room = self._rooms.get(campaign_id, [])
        if ws in room:
            room.remove(ws)

    async def broadcast(self, campaign_id: str, event: dict) -> None:
        """Send event to all clients in the campaign room; silently drop dead connections."""
        room = list(self._rooms.get(campaign_id, []))
        dead: List[WebSocket] = []
        for ws in room:
            try:
                await ws.send_json(event)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(campaign_id, ws)

    async def handle_connection(self, campaign_id: str, ws: WebSocket) -> None:
        """Convenience wrapper: connect → keep alive → clean disconnect."""
        await self.connect(campaign_id, ws)
        try:
            while True:
                await ws.receive_text()
        except WebSocketDisconnect:
            self.disconnect(campaign_id, ws)
        except Exception as exc:
            logger.warning(f"[ws] error for {campaign_id}: {exc}")
            self.disconnect(campaign_id, ws)


ws_manager = WebSocketManager()
