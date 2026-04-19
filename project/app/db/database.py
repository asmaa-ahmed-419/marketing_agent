# app/db/database.py
"""
All database interactions in one place.
Using SQLite via SQLModel — easy to swap for Postgres later.
"""

import json
import os
import uuid
from typing import Optional

from sqlmodel import SQLModel, Session, create_engine, select

from app.db.models import CampaignRow, PostRow, JobRow

# ── Engine ─────────────────────────────────────────────────────────────────────
DB_PATH      = os.environ.get("DB_PATH", "campaign.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


# ── Campaign ───────────────────────────────────────────────────────────────────

def db_save_campaign(campaign: dict) -> None:
    with Session(engine) as s:
        row = s.get(CampaignRow, campaign["id"])
        if row:
            row.status             = campaign.get("status", row.status)
            row.categories_json    = json.dumps(campaign.get("categories", []))
            row.product_image_path = campaign.get("product_image_path", row.product_image_path)
        else:
            row = CampaignRow(
                id                 = campaign["id"],
                product            = campaign["product"],
                description        = campaign["description"],
                audience           = campaign["audience"],
                duration           = campaign["duration"],
                status             = campaign.get("status", "pending"),
                product_image_path = campaign.get("product_image_path"),
                categories_json    = json.dumps(campaign.get("categories", [])),
            )
        s.add(row)
        s.commit()


def db_get_campaign(campaign_id: str) -> Optional[dict]:
    with Session(engine) as s:
        row = s.get(CampaignRow, campaign_id)
        if not row:
            return None
        d = row.model_dump()
        d["categories"] = json.loads(row.categories_json)
        return d


def db_list_campaigns() -> list[dict]:
    """Returns summary info for all campaigns (newest first)."""
    with Session(engine) as s:
        rows = s.exec(
            select(CampaignRow).order_by(CampaignRow.created_at.desc())
        ).all()
        return [
            {
                "id":         r.id,
                "product":    r.product,
                "audience":   r.audience,
                "duration":   r.duration,
                "status":     r.status,
                "created_at": r.created_at,
            }
            for r in rows
        ]


def db_update_category_status(campaign_id: str, category_id: str, status: str) -> None:
    """Patches the status field inside the categories JSON blob."""
    with Session(engine) as s:
        row = s.get(CampaignRow, campaign_id)
        if not row:
            return
        cats = json.loads(row.categories_json)
        for cat in cats:
            if cat["id"] == category_id:
                cat["status"] = status
        row.categories_json = json.dumps(cats)
        s.add(row)
        s.commit()


# ── Posts ──────────────────────────────────────────────────────────────────────

def db_save_post(post: dict) -> str:
    post_id = post.get("id") or str(uuid.uuid4())
    with Session(engine) as s:
        row = s.get(PostRow, post_id)
        if row:
            row.caption            = post.get("caption", row.caption)
            row.hashtags_json      = json.dumps(post.get("hashtags", json.loads(row.hashtags_json)))
            row.time               = post.get("time", row.time)
            row.platform           = post.get("platform", row.platform)
            row.image_path         = post.get("image_path", row.image_path)
            row.image_status       = post.get("image_status", row.image_status)
            row.visual_description = post.get("visual_description", row.visual_description)
        else:
            row = PostRow(
                id                 = post_id,
                campaign_id        = post["campaign_id"],
                category_id        = post["category_id"],
                day                = post["day"],
                caption            = post.get("caption", ""),
                hashtags_json      = json.dumps(post.get("hashtags", [])),
                time               = post.get("time", ""),
                platform           = post.get("platform", ""),
                image_path         = post.get("image_path"),
                image_status       = post.get("image_status", "pending"),
                visual_description = post.get("visual_description"),
            )
        s.add(row)
        s.commit()
    return post_id


def db_get_post(post_id: str) -> Optional[dict]:
    with Session(engine) as s:
        row = s.get(PostRow, post_id)
        return _post_to_dict(row) if row else None


def db_get_posts_for_category(category_id: str) -> list[dict]:
    with Session(engine) as s:
        rows = s.exec(
            select(PostRow)
            .where(PostRow.category_id == category_id)
            .order_by(PostRow.day)
        ).all()
        return [_post_to_dict(r) for r in rows]


def db_update_post(post_id: str, updates: dict) -> None:
    with Session(engine) as s:
        row = s.get(PostRow, post_id)
        if not row:
            return
        if "hashtags" in updates:
            row.hashtags_json = json.dumps(updates.pop("hashtags"))
        for key, val in updates.items():
            if hasattr(row, key):
                setattr(row, key, val)
        s.add(row)
        s.commit()


def _post_to_dict(row: PostRow) -> dict:
    d            = row.model_dump()
    d["hashtags"] = json.loads(row.hashtags_json)
    return d


# ── Job queue ──────────────────────────────────────────────────────────────────

def db_enqueue_job(job_type: str, payload: dict, max_attempts: int = 3) -> str:
    job_id = str(uuid.uuid4())
    with Session(engine) as s:
        s.add(JobRow(
            id           = job_id,
            job_type     = job_type,
            payload_json = json.dumps(payload),
            max_attempts = max_attempts,
        ))
        s.commit()
    return job_id


def db_claim_next_job() -> Optional[dict]:
    """Atomically claim one pending job. Returns None if queue is empty."""
    with Session(engine) as s:
        row = s.exec(
            select(JobRow)
            .where(JobRow.status == "pending")
            .where(JobRow.attempts < JobRow.max_attempts)
            .order_by(JobRow.created_at)
            .limit(1)
        ).first()

        if not row:
            return None

        row.status    = "running"
        row.attempts += 1
        s.add(row)
        s.commit()
        s.refresh(row)

        return {
            "id":           row.id,
            "job_type":     row.job_type,
            "payload":      json.loads(row.payload_json),
            "attempts":     row.attempts,
            "max_attempts": row.max_attempts,
        }


def db_mark_job_done(job_id: str) -> None:
    with Session(engine) as s:
        row = s.get(JobRow, job_id)
        if row:
            row.status = "done"
            s.add(row)
            s.commit()


def db_mark_job_failed(job_id: str, error: str, retry: bool = False) -> None:
    with Session(engine) as s:
        row = s.get(JobRow, job_id)
        if row:
            row.status = "pending" if retry else "failed"
            row.error  = error[:500]
            s.add(row)
            s.commit()
