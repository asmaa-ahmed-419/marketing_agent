# app/api/__init__.py
"""
Assembles all feature routers into a single `router` object.
main.py does: from app.api import router
"""

from fastapi import APIRouter

from app.api.campaigns  import router as campaigns_router
from app.api.categories import router as categories_router
from app.api.posts      import router as posts_router
from app.api.websocket  import router as websocket_router

router = APIRouter()
router.include_router(campaigns_router)
router.include_router(categories_router)
router.include_router(posts_router)
router.include_router(websocket_router)
