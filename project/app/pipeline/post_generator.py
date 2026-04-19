# app/pipeline/post_generator.py
"""
Generates social media post text for a single campaign day.
"""

import logging

from app.core.config import executor_llm
from app.core.prompts import GENERATOR_PROMPT
from app.core.utils import safe_format, robust_llm_json

logger = logging.getLogger(__name__)


def _build_history_summary(history: list[dict]) -> str:
    if not history:
        return "No previous posts."
    return "\n".join(f"Day {h['day']}: {h['summary']}" for h in history)


def generate_post_text(
    campaign: dict, category: dict, day_plan: dict, history: list[dict], ) -> dict:
    """
    Returns a dict with keys: caption, hashtags, time, platform.
    `history` is a list of {"day": int, "summary": str}.
    """
    prompt = safe_format(
        GENERATOR_PROMPT,
        product         = campaign["product"],
        audience        = campaign["audience"],
        platform        = day_plan["platform"],
        day             = str(day_plan["day"]),
        goal            = day_plan["goal"],
        idea            = day_plan["idea"],
        category_name        = category.get("name", ""),        # ← new
        category_description = category.get("description", ""), # ← new
        history_summary = _build_history_summary(history),
    )
    return robust_llm_json(executor_llm, prompt, expected_type=dict)
