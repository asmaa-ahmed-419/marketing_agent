# app/core/utils.py
import re
import json
import time
import logging

import openai

logger = logging.getLogger(__name__)

# Required keys every generated post must have
POST_REQUIRED_KEYS = {"caption", "hashtags", "call_to_action", "content_type", "tone"}


def safe_format(template: str, **kwargs) -> str:
    for key, value in kwargs.items():
        template = template.replace("{" + key + "}", str(value))
    return template


def extract_json(text: str):
    """
    Extract the first valid JSON object or array from an LLM response.
    Handles <think> blocks, markdown fences, and leading/trailing prose.
    """
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    text = re.sub(r"```(?:json)?\s*", "", text).replace("```", "").strip()

    # Try object first, then array
    for start_char, end_char in [('{', '}'), ('[', ']')]:
        start = text.find(start_char)
        end   = text.rfind(end_char)
        if start != -1 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except json.JSONDecodeError as exc:
                logger.debug(f"JSON decode failed: {exc}")

    raise ValueError(f"No valid JSON found in LLM response:\n{text[:500]}")


def _coerce_to_dict(result, raw: str) -> dict:
    """
    The LLM sometimes wraps a single post inside a list.
    If we got a list and the first element is a dict, unwrap it.
    Raises ValueError if we genuinely cannot get a dict.
    """
    if isinstance(result, list):
        # Take the first dict element
        for item in result:
            if isinstance(item, dict):
                logger.warning(
                    "[LLM] Response was a list — unwrapping first dict item. "
                    "Check the prompt if this happens repeatedly."
                )
                return item
        raise ValueError(
            f"Expected dict, got list with no dict items.\nRaw:\n{raw[:300]}"
        )
    if isinstance(result, dict):
        return result
    raise ValueError(
        f"Expected dict, got {type(result).__name__}.\nRaw:\n{raw[:300]}"
    )


def _validate_post_dict(d: dict) -> dict:
    """
    Ensure the post dict has all required keys.
    Missing keys are filled with safe defaults rather than crashing,
    but a warning is logged so you know the model under-delivered.
    """
    defaults = {
        "caption":      "",
        "hashtags":     [],
        "call_to_action": "",
        "content_type": "image",
        "tone":         "neutral",
        "time":         "",
        "platform":     "",
    }
    missing = POST_REQUIRED_KEYS - d.keys()
    if missing:
        logger.warning(f"[LLM] Post dict missing keys {missing} — using defaults")
    for key, default in defaults.items():
        d.setdefault(key, default)

    # Ensure hashtags is always a list of strings
    if not isinstance(d["hashtags"], list):
        d["hashtags"] = [str(d["hashtags"])]

    return d


def robust_llm_json(llm, prompt: str, expected_type: type = dict, retries: int = 3):
    """
    Call an LLM, parse JSON, coerce type if needed, and retry on parse failures.
    
    Special behaviour when expected_type=dict:
      - If the model returns a list whose first element is a dict, unwrap it.
      - If the model returns a post dict, validate and fill missing keys.
    """
    last_exc = None

    for attempt in range(1, retries + 1):
        try:
            raw    = llm.invoke(prompt).content
            logger.debug(f"[LLM raw attempt {attempt}]:\n{raw}")
            result = extract_json(raw)

            # ── Type coercion for dict ────────────────────────────────────
            if expected_type is dict:
                result = _coerce_to_dict(result, raw)
                # If this looks like a post dict, validate its schema
                if "caption" in result or "hashtags" in result:
                    result = _validate_post_dict(result)

            elif not isinstance(result, expected_type):
                raise ValueError(
                    f"Expected {expected_type.__name__}, got {type(result).__name__}."
                )

            return result

        except (
            openai.APIStatusError,
            openai.AuthenticationError,
            openai.RateLimitError,
            openai.NotFoundError,
        ) as exc:
            logger.error(f"[LLM] API error (no retry): {exc}")
            raise

        except Exception as exc:
            last_exc = exc
            logger.warning(f"[LLM] Attempt {attempt}/{retries} failed: {exc}")
            if attempt < retries:
                time.sleep(2 ** attempt)

    raise last_exc