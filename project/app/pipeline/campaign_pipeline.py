# app/pipeline/campaign_pipeline.py
"""
Async pipeline functions called by the worker.

generate_category()       — generates all post texts for one category,
                            then enqueues one image job per post.

generate_image_for_post() — generates the image for a single post.
"""

import asyncio
import logging
import uuid

from app.db.database import (
    db_get_campaign,
    db_save_post,
    db_get_post,
    db_update_post,
    db_update_category_status,
    db_enqueue_job,
)
from app.ws_manager import ws_manager
from app.pipeline.post_generator import generate_post_text
from app.pipeline.image_generator import generate_image

logger = logging.getLogger(__name__)


# ── Category generation ────────────────────────────────────────────────────────

async def generate_category(campaign_id: str, category_id: str) -> None:
    """
    Generates post text for every day in the category plan,
    saves each post to the DB, then queues an image job for each.
    """
    campaign = await asyncio.to_thread(db_get_campaign, campaign_id)
    if not campaign:
        logger.error(f"[pipeline] campaign {campaign_id} not found")
        return

    category = next(
        (c for c in campaign.get("categories", []) if c["id"] == category_id),
        None,
    )
    if not category:
        logger.error(f"[pipeline] category {category_id} not found")
        return

    if category.get("status") == "done":
        logger.info(f"[pipeline] category {category_id} already done — skipping")
        return

    # Mark as running
    await asyncio.to_thread(db_update_category_status, campaign_id, category_id, "running")
    await ws_manager.broadcast(campaign_id, {
        "type": "category_started", "category_id": category_id,
    })

    history: list[dict] = []

    for day_plan in category.get("plan", []):
        try:
            post_data = await asyncio.to_thread(
                generate_post_text, campaign, category, day_plan, history
            )

            post_id = str(uuid.uuid4())
            post = {
                "id":           post_id,
                "campaign_id":  campaign_id,
                "category_id":  category_id,
                "day":          day_plan["day"],
                "caption":      post_data.get("caption", ""),
                "hashtags":     post_data.get("hashtags", []),
                "time":         post_data.get("time", ""),
                "platform":     post_data.get("platform", day_plan["platform"]),
                "image_status": "pending",
                "call_to_action": post_data.get("call_to_action", ""),
                "content_type":   post_data.get("content_type", ""),
                "tone":           post_data.get("tone", ""),
                "category_description": category.get("description", ""),
            }

            await asyncio.to_thread(db_save_post, post)
            logger.info(f"[pipeline] ✍️  post created — day={day_plan['day']} cat={category_id}")

            await ws_manager.broadcast(campaign_id, {
                "type": "post_created", "category_id": category_id, "post": post,
            })

            # Queue image generation as an independent job (retries independently)
            await asyncio.to_thread(db_enqueue_job, "generate_image", {
                "campaign_id": campaign_id,
                "post_id":     post_id,
            })

            history.append({"day": day_plan["day"], "summary": post["caption"]})

        except Exception as exc:
            logger.error(f"[pipeline] day {day_plan['day']} failed: {exc}", exc_info=True)

    # Mark done
    await asyncio.to_thread(db_update_category_status, campaign_id, category_id, "done")
    await ws_manager.broadcast(campaign_id, {
        "type": "category_done", "category_id": category_id,
    })
    logger.info(f"[pipeline] ✅ category {category_id} complete")


# ── Image generation ───────────────────────────────────────────────────────────

async def generate_image_for_post(campaign_id: str, post_id: str) -> None:
    """
    Generates and saves the image for a single post.
    Uses product photo (image-to-image) if available; falls back to text-to-image.
    """
    campaign = await asyncio.to_thread(db_get_campaign, campaign_id)
    post     = await asyncio.to_thread(db_get_post, post_id)

    if not campaign or not post:
        logger.error(f"[pipeline] campaign or post not found: {campaign_id} / {post_id}")
        return

    await asyncio.to_thread(db_update_post, post_id, {"image_status": "running"})

    try:
        filepath = await asyncio.to_thread(generate_image, campaign, post)
        
        await asyncio.to_thread(db_update_post, post_id, {
            "image_path":   filepath,
            "image_status": "done",
        })

        await ws_manager.broadcast(campaign_id, {
            "type": "image_done", "post_id": post_id,
        })

    except Exception as exc:
        logger.error(f"[pipeline] image failed for post {post_id}: {exc}", exc_info=True)
        await asyncio.to_thread(db_update_post, post_id, {"image_status": "failed"})
        await ws_manager.broadcast(campaign_id, {
            "type": "image_failed", "post_id": post_id, "error": str(exc),
        })
