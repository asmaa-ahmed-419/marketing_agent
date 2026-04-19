# app/pipeline/planner_service.py
"""
Calls the LLM to produce a campaign plan (list of categories with day plans).
No LangGraph needed — it's a single synchronous LLM call.
"""

import logging

from app.core.config import planner_llm
from app.core.prompts import PLANNER_PROMPT
from app.core.utils import safe_format, robust_llm_json

logger = logging.getLogger(__name__)


def plan_campaign(
    product: str,
    description: str,
    audience: str,
    duration: int,
) -> list[dict]:
    """
    Returns a list of category dicts, each shaped as:
      {"id": "awareness", "name": "Awareness", "plan": [...], "status": "pending"}
    """
    prompt = safe_format(
        PLANNER_PROMPT,
        product     = product,
        description = description,
        audience    = audience,
        duration    = str(duration),
    )

    raw_categories = robust_llm_json(planner_llm, prompt, expected_type=list)

    # Normalise: model might return a single dict instead of a list
    if isinstance(raw_categories, dict):
        raw_categories = [raw_categories]

    categories = []
    for cat in raw_categories:
        try:
            name = cat["category"]
            categories.append({
                "id":     name.lower().replace(" ", "_"),
                "name":   name,
                "description": cat.get("description", ""),
                "plan":   cat.get("plan", []),
                "status": "pending",
            })
        except Exception as exc:
            logger.warning(f"Skipping malformed category {cat}: {exc}")

    if not categories:
        raise ValueError("Planner returned no usable categories.")

    return categories
