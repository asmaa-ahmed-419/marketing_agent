# app/pipeline/image_generator.py
"""
Image generation pipeline.

Case A — product image provided:
    1. Build a SCENE-ONLY prompt (no product description — photo is composited in)
    2. Convert PIL image to bytes (API does not accept PIL.Image directly)
    3. Call image-to-image with high strength preservation
    4. On failure: retry once, then fall back to Case B

Case B — no product image:
    1. Build a VIBE/ATMOSPHERE prompt (no fake product)
    2. Call text-to-image
"""

import io
import os
import logging
from pathlib import Path
from PIL import Image

from app.core.config import (
    executor_llm,
    image_client,
    IMAGE_TEXT_TO_IMAGE_MODEL,
    IMAGE_TO_IMAGE_MODEL,
    ASSETS_DIR,
)
from app.core.prompts import IMAGE_SCENE_PROMPT, IMAGE_VIBE_PROMPT
from app.core.utils import safe_format

logger = logging.getLogger(__name__)


# ── Helpers ────────────────────────────────────────────────────────────────────

def _pil_to_bytes(img: Image.Image) -> bytes:
    """Convert a PIL image to JPEG bytes. The HF API requires bytes, not PIL.Image."""
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95)
    buf.seek(0)
    return buf.read()


def _save_result(image: Image.Image, campaign_id: str, post_id: str) -> str:
    save_dir = Path(ASSETS_DIR) / campaign_id
    save_dir.mkdir(parents=True, exist_ok=True)
    filepath = save_dir / f"{post_id}.jpg"
    image.save(str(filepath), format="JPEG", quality=95)
    return str(filepath)


# ── Prompt builders ────────────────────────────────────────────────────────────

def build_scene_prompt(campaign: dict, post: dict) -> str:
    """
    Case A: Product photo exists.
    Build a scene-ONLY prompt — the product identity comes from the photo, not the text.
    """
    return executor_llm.invoke(
        safe_format(
            IMAGE_SCENE_PROMPT,
            caption              = post["caption"],
            product              = campaign["product"],
            platform             = post["platform"],
            category_description = post.get("category_description", ""),
        )
    ).content.strip()


def build_vibe_prompt(campaign: dict, post: dict) -> str:
    """
    Case B: No product photo.
    Build an atmospheric/lifestyle prompt — never invent the product visually.
    """
    return executor_llm.invoke(
        safe_format(
            IMAGE_VIBE_PROMPT,
            caption              = post["caption"],
            product              = campaign["product"],
            platform             = post["platform"],
            category_description = post.get("category_description", ""),
        )
    ).content.strip()


# ── Main entry point ───────────────────────────────────────────────────────────

def generate_image(campaign: dict, post: dict) -> str:
    """
    Generate and save an ad image for a post. Returns the saved file path.

    Builds the visual prompt internally:
      - Product image present → build_scene_prompt → image-to-image (FLUX.2-dev)
      - No product image      → build_vibe_prompt  → text-to-image  (FLUX.1-schnell)
    """
    product_image_path = campaign.get("product_image_path")
    has_product_image  = bool(product_image_path and os.path.exists(product_image_path))

    # ── Case A: product image provided ────────────────────────────────────────
    if has_product_image:
        scene_prompt = build_scene_prompt(campaign, post)
        logger.info(f"[image] Case A — scene prompt: {scene_prompt[:120]}…")

        # Load product image once and convert to bytes immediately
        try:
            pil_img   = Image.open(product_image_path).convert("RGB")
            img_bytes = _pil_to_bytes(pil_img)
        except Exception as exc:
            logger.error(f"[image] Cannot open product image '{product_image_path}': {exc}")
            # Can't use the product image at all — fall through to Case B
            has_product_image = False

        if has_product_image:
            # Attempt 1
            for attempt in range(1, 3):   # 2 attempts max
                try:
                    logger.info(
                        f"[image] image-to-image attempt {attempt} "
                        f"({IMAGE_TO_IMAGE_MODEL}) post={post['id']}"
                    )
                    result = image_client.image_to_image(
                        img_bytes,                # ← bytes, not PIL.Image
                        prompt           = scene_prompt,
                        model            = IMAGE_TO_IMAGE_MODEL,
                        strength         = 0.35,  # low strength = high product preservation
                    )
                    path = _save_result(result, campaign["id"], post["id"])
                    logger.info(f"[image] ✅ image-to-image saved → {path}")
                    return path

                except Exception as exc:
                    logger.warning(
                        f"[image] image-to-image attempt {attempt} failed: {exc}"
                    )
                    if attempt == 1:
                        # Rebuild bytes from scratch before retry
                        try:
                            img_bytes = _pil_to_bytes(Image.open(product_image_path).convert("RGB"))
                        except Exception:
                            break   # can't recover the image — skip to fallback

            # Both attempts failed → fall through to text-to-image (vibe, no product)
            logger.warning(
                "[image] image-to-image exhausted — falling back to vibe text-to-image. "
                "No fake product will be rendered."
            )

    # ── Case B: no product image (or fallback from Case A) ────────────────────
    vibe_prompt = build_vibe_prompt(campaign, post)
    logger.info(f"[image] Case B — vibe prompt: {vibe_prompt[:120]}…")

    try:
        result = image_client.text_to_image(
            vibe_prompt,
            model = IMAGE_TEXT_TO_IMAGE_MODEL,
        )
        path = _save_result(result, campaign["id"], post["id"])
        logger.info(f"[image] ✅ text-to-image saved → {path}")
        return path

    except Exception as exc:
        # This is a hard failure — log clearly and re-raise so the worker can mark the job failed
        logger.error(
            f"[image] ❌ text-to-image also failed for post {post['id']}: {exc}",
            exc_info=True,
        )
        raise