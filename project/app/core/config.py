# app/core/config.py
import os
from pathlib import Path

from langchain_openai import ChatOpenAI
from huggingface_hub import InferenceClient
import dotenv

dotenv.load_dotenv()

# ── Directory paths ────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).resolve().parent.parent   # app/
ASSETS_DIR = BASE_DIR / "assets"
ASSETS_DIR.mkdir(exist_ok=True)


# ── LLMs ──────────────────────────────────────────────────────────────────────
planner_llm = ChatOpenAI(
    model    = "meta-llama/Llama-3.1-8B-Instruct",
    base_url = "https://router.huggingface.co/v1",
    api_key  = os.environ["HF_TOKEN"],
    temperature = 0.7,
)

executor_llm = ChatOpenAI(
    model    = "Qwen/Qwen2.5-7B-Instruct",
    base_url = "https://router.huggingface.co/v1",
    api_key  = os.environ["HF_TOKEN"],
    temperature = 0.7,
)

# ── Image client ───────────────────────────────────────────────────────────────

IMAGE_TEXT_TO_IMAGE_MODEL = "black-forest-labs/FLUX.1-schnell"   # no product image
IMAGE_TO_IMAGE_MODEL      = "black-forest-labs/FLUX.2-dev"        # product image uploaded

image_client = InferenceClient(
    provider = "hf-inference",
    api_key  = os.environ["HF_TOKEN"],
)
