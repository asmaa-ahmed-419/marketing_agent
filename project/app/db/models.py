# app/db/models.py
"""SQLModel table definitions — these map directly to SQLite tables."""

import json
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class CampaignRow(SQLModel, table=True):
    __tablename__ = "campaigns"

    id:                str  = Field(primary_key=True)
    product:           str
    description:       str
    audience:          str
    duration:          int
    status:            str  = "pending"
    product_image_path: Optional[str] = None          # path to uploaded product image
    categories_json:   str  = "[]"                    # JSON list of category dicts
    created_at:        str  = Field(default_factory=_now)


class PostRow(SQLModel, table=True):
    __tablename__ = "posts"

    id:                 str           = Field(primary_key=True)
    campaign_id:        str           = Field(index=True)
    category_id:        str           = Field(index=True)
    day:                int
    caption:            str           = ""
    hashtags_json:      str           = "[]"
    time:               str           = ""
    platform:           str           = ""
    image_path:         Optional[str] = None
    image_status:       str           = "pending"     # pending | running | done | failed
    visual_description: Optional[str] = None
    call_to_action: str           = ""
    content_type:   str           = ""   # image | carousel | reel | story
    tone:           str           = ""   # emotional | educational | etc.


class JobRow(SQLModel, table=True):
    __tablename__ = "jobs"

    id:           str           = Field(primary_key=True, default_factory=lambda: str(uuid.uuid4()))
    job_type:     str                                  # generate_category | generate_image
    payload_json: str                                  # serialised dict
    status:       str           = "pending"            # pending | running | done | failed
    attempts:     int           = 0
    max_attempts: int           = 3
    error:        Optional[str] = None
    created_at:   str           = Field(default_factory=_now)
