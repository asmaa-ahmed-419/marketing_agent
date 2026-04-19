# app/api/categories.py
"""
Category endpoints:
  POST   /campaigns/{id}/categories                          — add a category manually
  POST   /campaigns/{id}/categories/{cat_id}/generate       — queue post generation
  POST   /campaigns/{id}/categories/{cat_id}/edit-plan      — AI-edit the day plan
"""

import asyncio
import json
import logging

from fastapi import APIRouter, HTTPException

from app.db.database import db_get_campaign, db_save_campaign, db_enqueue_job
from app.core.config import executor_llm
from app.core.prompts import PLAN_EDITOR_PROMPT
from app.core.utils import safe_format, robust_llm_json
from app.api.schemas import AddCategoryRequest, EditPlanRequest

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/campaigns", tags=["Categories"])


# ── Shared guard ───────────────────────────────────────────────────────────────

async def _get_campaign_or_404(campaign_id: str) -> dict:
    campaign = await asyncio.to_thread(db_get_campaign, campaign_id)
    if not campaign:
        raise HTTPException(404, "Campaign not found")
    return campaign


async def _get_category_or_404(campaign: dict, category_id: str) -> dict:
    cat = next((c for c in campaign["categories"] if c["id"] == category_id), None)
    if not cat:
        raise HTTPException(404, f"Category '{category_id}' not found")
    return cat


# ── Add category manually ──────────────────────────────────────────────────────

@router.post("/{campaign_id}/categories")
async def add_category(campaign_id: str, body: AddCategoryRequest):
    """
    Manually add a new category to an existing campaign.
    Useful when the user wants a specific angle the planner didn't pick.
    """
    campaign = await _get_campaign_or_404(campaign_id)

    new_id = body.name.lower().replace(" ", "_")
    if any(c["id"] == new_id for c in campaign["categories"]):
        raise HTTPException(409, f"Category '{new_id}' already exists")

    new_cat = {
        "id":          new_id,
        "name":        body.name,
        "description": body.description,
        "plan":        body.plan,
        "status":      "pending",
    }
    campaign["categories"].append(new_cat)
    await asyncio.to_thread(db_save_campaign, campaign)

    return {"status": "added", "category": new_cat}


# ── Trigger generation ─────────────────────────────────────────────────────────

@router.post("/{campaign_id}/categories/{category_id}/generate")
async def trigger_generation(campaign_id: str, category_id: str):
    """
    Queue post generation for one category.
    The background worker picks it up within ~2 seconds.
    """
    campaign = await _get_campaign_or_404(campaign_id)
    cat      = await _get_category_or_404(campaign, category_id)

    if cat["status"] == "running":
        return {"status": "already_running"}
    if cat["status"] == "done":
        return {"status": "already_done"}

    await asyncio.to_thread(db_enqueue_job, "generate_category", {
        "campaign_id": campaign_id,
        "category_id": category_id,
    })
    return {"status": "queued", "category_id": category_id}


# ── AI plan editor ─────────────────────────────────────────────────────────────

@router.post("/{campaign_id}/categories/{category_id}/edit-plan")
async def edit_category_plan(campaign_id: str, category_id: str, body: EditPlanRequest):
    """
    Edit a category's day plan or description using a natural language instruction.

    Examples:
      "Change day 2 platform to TikTok"
      "Make all goals more aggressive"
      "Add a day 4 focused on Instagram Stories"

    The category status is reset to pending so it can be re-generated with the new plan.
    """
    campaign = await _get_campaign_or_404(campaign_id)
    cat      = await _get_category_or_404(campaign, category_id)

    prompt = safe_format(
        PLAN_EDITOR_PROMPT,
        category_name        = cat["name"],
        category_description = cat.get("description", ""),
        current_plan         = json.dumps(cat["plan"], indent=2),
        instruction          = body.instruction,
    )

    try:
        result = await asyncio.to_thread(robust_llm_json, executor_llm, prompt, dict)
    except Exception as exc:
        logger.error(f"[categories] plan edit failed: {exc}", exc_info=True)
        raise HTTPException(500, detail=f"Plan edit failed: {exc}")

    # Patch only the fields the LLM returned
    cats = campaign["categories"]
    for c in cats:
        if c["id"] == category_id:
            if "description" in result:
                c["description"] = result["description"]
            if "plan" in result:
                c["plan"] = result["plan"]
            c["status"] = "pending"   # reset so it can be re-generated

    campaign["categories"] = cats
    await asyncio.to_thread(db_save_campaign, campaign)

    updated_cat = next(c for c in cats if c["id"] == category_id)
    return {"status": "updated", "category": updated_cat}
