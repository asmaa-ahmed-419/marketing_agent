# app/worker.py
"""
Persistent SQLite-backed job worker.

Why not FastAPI BackgroundTasks?
  - No retry on failure
  - Jobs lost on server restart
  - No visibility into running/failed state

This worker:
  - Polls the DB for pending jobs every POLL_INTERVAL seconds
  - Runs one job at a time as an asyncio task (safe with SQLite)
  - Retries up to max_attempts on failure
  - Survives server restarts (pending jobs are re-claimed automatically)

To scale later: replace db_claim_next_job() with Redis BLPOP or ARQ.
"""

import asyncio
import logging

from app.db.database import db_claim_next_job, db_mark_job_done, db_mark_job_failed

logger = logging.getLogger(__name__)

POLL_INTERVAL = 1.5   # seconds between polls when queue is empty
_running = False


async def _process_job(job: dict) -> None:
    job_id   = job["id"]
    job_type = job["job_type"]
    payload  = job["payload"]

    logger.info(f"[worker] job {job_id} type={job_type} attempt={job['attempts']}")

    try:
        if job_type == "generate_category":
            from app.pipeline.campaign_pipeline import generate_category
            await generate_category(payload["campaign_id"], payload["category_id"])

        elif job_type == "generate_image":
            from app.pipeline.campaign_pipeline import generate_image_for_post
            await generate_image_for_post(payload["campaign_id"], payload["post_id"])

        else:
            raise ValueError(f"Unknown job type: {job_type}")

        db_mark_job_done(job_id)
        logger.info(f"[worker] ✅ job {job_id} done")

    except Exception as exc:
        should_retry = job["attempts"] < job["max_attempts"]
        db_mark_job_failed(job_id, str(exc), retry=should_retry)
        logger.error(f"[worker] ❌ job {job_id} failed (retry={should_retry}): {exc}", exc_info=True)


async def run_worker() -> None:
    global _running
    _running = True
    logger.info("[worker] started")

    while _running:
        try:
            job = await asyncio.to_thread(db_claim_next_job)

            if job:
                # Fire-and-forget — worker loop stays free to claim the next job
                asyncio.create_task(_process_job(job))
            else:
                await asyncio.sleep(POLL_INTERVAL)

        except asyncio.CancelledError:
            break
        except Exception as exc:
            logger.error(f"[worker] unexpected error: {exc}", exc_info=True)
            await asyncio.sleep(POLL_INTERVAL)

    logger.info("[worker] stopped")


def stop_worker() -> None:
    global _running
    _running = False
