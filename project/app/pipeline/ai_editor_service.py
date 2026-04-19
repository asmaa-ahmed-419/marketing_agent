# app/pipeline/ai_editor_service.py
"""
Edits a post's caption and hashtags based on a user instruction.
Resets the image so it gets regenerated with the new content.
"""

import logging

from app.core.config import executor_llm
from app.core.prompts import AI_EDITOR_PROMPT
from app.core.utils import safe_format, robust_llm_json

logger = logging.getLogger(__name__)


def edit_post(post: dict, instruction: str) -> dict:
    """
    Apply `instruction` to `post` and return the updated post dict.
    Image is reset to pending so it will be regenerated.
    """
    prompt = safe_format(
        AI_EDITOR_PROMPT,
        caption     = post["caption"],
        hashtags    = ", ".join(post.get("hashtags", [])),
        platform    = post["platform"],
        day         = str(post["day"]),
        instruction = instruction,
    )

    result = robust_llm_json(executor_llm, prompt, expected_type=dict)

    updated = dict(post)
    if "caption" in result:
        updated["caption"] = result["caption"]
    if "hashtags" in result:
        updated["hashtags"] = result["hashtags"]

    # Invalidate stale image — will be re-queued by the route handler
    updated["image_path"]   = None
    updated["image_status"] = "pending"

    logger.info(f"[editor] post {post['id']} updated")
    return updated
