# main.py
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.core.config import ASSETS_DIR

logging.basicConfig(
    level  = logging.INFO,
    format = "%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ───────────────────────────────────────────────────────────────
    from app.db.database import init_db
    from app.worker import run_worker

    logger.info("Initialising database…")
    init_db()
    logger.info("Database ready")

    worker_task = asyncio.create_task(run_worker())
    logger.info("Job worker started")

    yield

    # ── Shutdown ──────────────────────────────────────────────────────────────
    from app.worker import stop_worker
    stop_worker()
    worker_task.cancel()
    try:
        await worker_task
    except asyncio.CancelledError:
        pass
    logger.info("Job worker stopped")


app = FastAPI(
    title       = "AI Marketing Campaign API",
    description = "Generates multi-category social media campaigns.",
    version     = "3.0.0",
    lifespan    = lifespan,
)

from app.api import router
app.include_router(router)

# Serve generated images as static files
app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")
