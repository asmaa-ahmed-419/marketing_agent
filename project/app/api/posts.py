# app/api/posts.py
"""
Post endpoints:
  GET    /campaigns/{id}/categories/{cat_id}/posts     — list posts for a category
  GET    /campaigns/{id}/posts/{post_id}/image         — serve the generated image file
  POST   /campaigns/{id}/posts/{post_id}/edit          — AI-edit caption & hashtags
  POST   /campaigns/{id}/posts/{post_id}/regenerate-image — re-queue image generation
"""

import asyncio
import logging
import os

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.db.database import (
    db_get_campaign,
    db_get_post,
    db_get_posts_for_category,
    db_update_post,
    db_enqueue_job,
)
from app.pipeline.ai_editor_service import edit_post
from app.core.config import executor_llm
from app.core.prompts import IMAGE_EDIT_PROMPT
from app.core.utils import safe_format
from app.api.schemas import EditPostRequest, RegenerateImageRequest

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/campaigns", tags=["Posts"])


# ── Shared guard ───────────────────────────────────────────────────────────────

async def _get_post_or_404(post_id: str) -> dict:
    post = await asyncio.to_thread(db_get_post, post_id)
    if not post:
        raise HTTPException(404, "Post not found")
    return post


# ── List posts for a category ──────────────────────────────────────────────────

@router.get("/{campaign_id}/categories/{category_id}/posts")
async def get_category_posts(campaign_id: str, category_id: str):
    """Return all posts for a category, ordered by day."""
    campaign = await asyncio.to_thread(db_get_campaign, campaign_id)
    if not campaign:
        raise HTTPException(404, "Campaign not found")

    cat   = next((c for c in campaign["categories"] if c["id"] == category_id), None)
    posts = await asyncio.to_thread(db_get_posts_for_category, category_id)

    return {
        "category_id": category_id,
        "status":      cat["status"] if cat else "unknown",
        "posts":       posts,
    }


# ── Serve image file ───────────────────────────────────────────────────────────

@router.get("/{campaign_id}/posts/{post_id}/image")
async def get_post_image(campaign_id: str, post_id: str):
    """Stream the generated JPEG image for a post."""
    post = await _get_post_or_404(post_id)
    path = post.get("image_path")

    if not path or not os.path.exists(path):
        raise HTTPException(
            425,
            detail=f"Image not ready (status: {post.get('image_status', 'unknown')})",
        )
    return FileResponse(path, media_type="image/jpeg")


# ── AI-edit caption & hashtags ─────────────────────────────────────────────────

@router.post("/{campaign_id}/posts/{post_id}/edit")
async def edit_post_route(campaign_id: str, post_id: str, body: EditPostRequest):
    """
    Edit a post's caption and hashtags using a natural language instruction.
    The image is reset to pending and automatically re-queued for regeneration.
    """
    post = await _get_post_or_404(post_id)

    try:
        updated = await asyncio.to_thread(edit_post, post, body.instruction)
    except Exception as exc:
        logger.error(f"[posts] edit failed for {post_id}: {exc}", exc_info=True)
        raise HTTPException(500, detail=f"Edit failed: {exc}")

    await asyncio.to_thread(db_update_post, post_id, {
        "caption":      updated["caption"],
        "hashtags":     updated["hashtags"],
        "image_path":   None,
        "image_status": "pending",
    })

    # Always re-generate the image to match the new caption
    await asyncio.to_thread(db_enqueue_job, "generate_image", {
        "campaign_id": campaign_id,
        "post_id":     post_id,
    })

    return {
        "status":   "edited",
        "post_id":  post_id,
        "caption":  updated["caption"],
        "hashtags": updated["hashtags"],
    }


# ── Regenerate image with optional instruction ────────────────────────────────

@router.post("/{campaign_id}/posts/{post_id}/regenerate-image")
async def regenerate_image(campaign_id: str, post_id: str, body: RegenerateImageRequest):
    """
    Re-generate the image for a post, optionally with a new visual instruction.

    Without instruction: re-runs the same visual description.
    With instruction:    the LLM rewrites the visual description first, then re-generates.

    Examples:
      "Use a dark moody background"
      "Show the product outdoors at sunset"
      "Make it look more minimalist"
    """
    post = await _get_post_or_404(post_id)

    # If an instruction was given, rewrite the visual description first
    if body.instruction.strip():
        campaign = await asyncio.to_thread(db_get_campaign, campaign_id)
        if not campaign:
            raise HTTPException(404, "Campaign not found")

        original_desc = post.get("visual_description") or post["caption"]

        edit_prompt = safe_format(
            IMAGE_EDIT_PROMPT,
            original_description = original_desc,
            caption              = post["caption"],
            product              = campaign["product"],
            platform             = post["platform"],
            instruction          = body.instruction,
        )
        try:
            new_desc = await asyncio.to_thread(
                lambda: executor_llm.invoke(edit_prompt).content.strip()
            )
            await asyncio.to_thread(
                db_update_post, post_id, {"visual_description": new_desc}
            )
            logger.info(f"[posts] visual description updated for {post_id}")
        except Exception as exc:
            logger.warning(
                f"[posts] could not rewrite visual description for {post_id}: {exc}"
            )
            # Non-fatal — continue with original description

    # Reset image and queue regeneration
    await asyncio.to_thread(db_update_post, post_id, {
        "image_path":   None,
        "image_status": "pending",
    })
    await asyncio.to_thread(db_enqueue_job, "generate_image", {
        "campaign_id": campaign_id,
        "post_id":     post_id,
    })

    return {"status": "queued", "post_id": post_id}
