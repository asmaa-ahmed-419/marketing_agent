# app/api/schemas.py
"""
All Pydantic request/response schemas in one place.
Import from here in every router file — never redefine in multiple places.
"""

from pydantic import BaseModel, Field


class EditPostRequest(BaseModel):
    instruction: str = Field(..., description="Natural language edit instruction for the post caption/hashtags")


class EditPlanRequest(BaseModel):
    instruction: str = Field(..., description="Natural language instruction to modify a category's day plan")


class RegenerateImageRequest(BaseModel):
    instruction: str = Field(
        default="",
        description="Optional instruction to change the image style/scene before regenerating",
    )


class AddCategoryRequest(BaseModel):
    name:        str  = Field(...,  description="Category name, e.g. 'Influencer Collab'")
    description: str  = Field("",  description="Short description of this category's angle")
    plan:        list = Field([], description="Optional pre-built day plan; AI can generate later")
