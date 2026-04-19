# app/api/campaigns.py
"""
Campaign endpoints:
  POST   /campaigns                    — create a new campaign (with optional product image)
  GET    /campaigns                    — list all campaigns
  GET    /campaigns/{id}               — get full campaign details
  GET    /campaigns/{id}/status        — get per-category generation status
"""

import asyncio
import logging
import os
import uuid

from fastapi import APIRouter, HTTPException, UploadFile, File, Form

from app.db.database import db_save_campaign, db_get_campaign, db_list_campaigns
from app.pipeline.planner_service import plan_campaign
from app.core.config import ASSETS_DIR

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/campaigns", tags=["Campaigns"])


@router.post("")
async def create_campaign(
    product:     str        = Form(...),
    description: str        = Form(""),
    audience:    str        = Form(""),
    duration:    int        = Form(3),
    image:       UploadFile = File(None),
):
    """
    Create a campaign. The planner LLM chooses relevant categories and builds
    a day-by-day content plan for each. Optionally accepts a product image for
    image-to-image ad generation later.
    """
    campaign_id = str(uuid.uuid4())

    # ── Save product image (if provided) ──────────────────────────────────────
    product_image_path = None
    if image and image.filename:
        img_dir  = ASSETS_DIR / campaign_id
        img_dir.mkdir(parents=True, exist_ok=True)
        ext      = os.path.splitext(image.filename)[1] or ".jpg"
        img_path = img_dir / f"product{ext}"

        if not img_path.exists():          # never overwrite an existing upload
            content = await image.read()
            img_path.write_bytes(content)
            logger.info(f"[campaigns] product image saved: {img_path}")

        product_image_path = str(img_path)

    # ── Run planner ────────────────────────────────────────────────────────────
    try:
        categories = await asyncio.to_thread(
            plan_campaign, product, description, audience, duration
        )
    except Exception as exc:
        logger.error(f"[campaigns] planner failed: {exc}", exc_info=True)
        raise HTTPException(500, detail=f"Planner failed: {exc}")

    campaign = {
        "id":                 campaign_id,
        "product":            product,
        "description":        description,
        "audience":           audience,
        "duration":           duration,
        "status":             "ready",
        "product_image_path": product_image_path,
        "categories":         categories,
    }
    await asyncio.to_thread(db_save_campaign, campaign)

    return {
        "campaign_id":       campaign_id,
        "categories":        [{"id": c["id"], "name": c["name"]} for c in categories],
        "has_product_image": product_image_path is not None,
    }


@router.get("")
async def list_campaigns():
    """Return summary info for all campaigns, newest first."""
    campaigns = await asyncio.to_thread(db_list_campaigns)
    return {"campaigns": campaigns}


@router.get("/{campaign_id}")
async def get_campaign(campaign_id: str):
    """Return the full campaign document including categories and their plans."""
    campaign = await asyncio.to_thread(db_get_campaign, campaign_id)
    if not campaign:
        raise HTTPException(404, "Campaign not found")
    return campaign


@router.get("/{campaign_id}/status")
async def get_status(campaign_id: str):
    """Return the generation status of every category in the campaign."""
    campaign = await asyncio.to_thread(db_get_campaign, campaign_id)
    if not campaign:
        raise HTTPException(404, "Campaign not found")
    return {
        "campaign_id": campaign_id,
        "categories": [
            {"id": c["id"], "name": c["name"], "status": c["status"]}
            for c in campaign["categories"]
        ],
    }
