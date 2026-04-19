# app/api/websocket.py
"""
WebSocket endpoint:
  WS /ws/{campaign_id}   — real-time event stream for a campaign

Events pushed to the client:
  post_created   — new post text was written
  image_done     — image finished generating
  image_failed   — image generation failed
  category_done  — all posts + images for a category are ready

JavaScript usage:
    const ws = new WebSocket("ws://localhost:8000/ws/<campaign_id>");
    ws.onmessage = e => console.log(JSON.parse(e.data));
"""

import asyncio

from fastapi import APIRouter, WebSocket

from app.db.database import db_get_campaign
from app.ws_manager import ws_manager

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/{campaign_id}")
async def websocket_endpoint(campaign_id: str, ws: WebSocket):
    campaign = await asyncio.to_thread(db_get_campaign, campaign_id)
    if not campaign:
        await ws.close(code=4004, reason="Campaign not found")
        return
    await ws_manager.handle_connection(campaign_id, ws)
