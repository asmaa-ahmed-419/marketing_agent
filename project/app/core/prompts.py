# app/core/prompts.py
#
# All LLM prompts live here so they're easy to tune without touching logic.
# safe_format() replaces {key} → value — no need to escape braces in JSON examples.


# ── PLANNER ── (replace existing PLANNER_PROMPT)
PLANNER_PROMPT = """
You are a senior marketing strategist.

Analyze the product below and choose ONLY the most relevant campaign categories (3–6 max).

Product: {product}
Description: {description}
Audience: {audience}
Campaign duration: {duration} months

For EACH selected category:
- Write a short description (1–2 sentences) explaining why this category fits the product.
- Generate a 3-day sample plan. Each day: day, goal, idea, platform.

Return a JSON ARRAY only — no markdown, no explanation:
[
  {
    "category": "awareness",
    "description": "Build initial brand recognition among eco-conscious buyers.",
    "plan": [
      {"day": 1, "goal": "...", "idea": "...", "platform": "..."},
      {"day": 2, "goal": "...", "idea": "...", "platform": "..."},
      {"day": 3, "goal": "...", "idea": "...", "platform": "..."}
    ]
  }
]
"""


# ── GENERATOR ── (replace existing GENERATOR_PROMPT)
GENERATOR_PROMPT = """You are a social media copywriter. Write ONE post for this campaign day.

Product:              {product}
Audience:             {audience}
Platform:             {platform}
Day:                  {day}
Goal:                 {goal}
Idea:                 {idea}
Category:             {category_name}
Category description: {category_description}
Previous posts:       {history_summary}

STRICT OUTPUT RULES — violating any rule makes the output unusable:
1. Return EXACTLY ONE JSON object. NOT a list. NOT multiple objects.
2. The object MUST have these exact keys:
   "caption"        → string, 2–4 engaging sentences
   "hashtags"       → array of 4–6 strings, each starting with #
   "call_to_action" → string, one clear CTA sentence
   "content_type"   → one of: image | carousel | reel | story
   "tone"           → one of: emotional | educational | humorous | inspiring | urgent
   "time"           → string, best posting time as HH:MM
   "platform"       → string, same as Platform above
3. No markdown. No explanation. No text before or after the JSON.
4. If you are tempted to return a list, return ONLY the first item as a dict instead.

Example of correct output:
{"caption":"Your caption here.","hashtags":["#tag1","#tag2","#tag3","#tag4"],"call_to_action":"Shop now at our link in bio.","content_type":"image","tone":"inspiring","time":"09:00","platform":"Instagram"}
"""

# ── PLAN EDITOR ── (new)
PLAN_EDITOR_PROMPT = """Edit this campaign category plan based on the user's instruction.

Category name: {category_name}
Category description: {category_description}
Current plan:
{current_plan}

Instruction: {instruction}

You may:
- Modify existing days (change goal, idea, or platform)
- Add new days
- Remove days
- Update the category description

Return ONLY a raw JSON object — no markdown, no explanation:
{{
  "description": "updated category description",
  "plan": [
    {{"day": 1, "goal": "...", "idea": "...", "platform": "..."}},
    ...
  ]
}}
"""


# ── IMAGE EDITOR ── (new)
IMAGE_EDIT_PROMPT = """Rewrite this image generation prompt based on the user's instruction.

Original visual description: {original_description}
Post caption: {caption}
Product: {product}
Platform: {platform}
Instruction: {instruction}

Return ONE plain sentence describing the new image — no quotes, no markdown.
"""


IMAGE_DESCRIPTION_PROMPT = """

Write a concise image generation prompt for a professional product advertisement.

Product:      {product}
Description:  {description}
Post caption: {caption}
Platform:     {platform}

Rules:
- Product must be the centerpiece.
- Describe scene, lighting, mood, background, and composition.
- Professional advertising photography style.

Return ONE plain sentence — no quotes, no markdown.
"""

# Case A — product image IS provided.
# Goal: describe only the SCENE. The product itself will be composited in from the photo.
# Never describe what the product looks like — that is already determined by the photo.
IMAGE_SCENE_PROMPT = """Write an image generation prompt for a marketing scene.

A product photo will be composited into this scene — DO NOT describe the product itself.
Your job is ONLY to describe the environment around the product.

Post caption:    {caption}
Product name:    {product}
Platform:        {platform}
Campaign vibe:   {category_description}

Rules:
- Describe ONLY the background, setting, lighting, mood, and atmosphere.
- Do NOT mention the product's shape, color, label, or any physical feature.
- The scene must feel like a real advertising photo background.
- End with: "professional product photography, sharp focus, 4k, advertising quality"

Return ONE plain sentence. No quotes. No markdown.

Example: "Sunlit wooden table with green leaves and a glass of water in the background, warm morning light, clean minimalist style, professional product photography, sharp focus, 4k, advertising quality"
"""


# Case B — NO product image.
# Goal: generate an atmospheric scene that matches the post vibe.
# Never invent or render a fake product.
IMAGE_VIBE_PROMPT = """Write an image generation prompt for a marketing atmosphere shot.

There is no product photo. Generate a mood/vibe scene only — do NOT show or invent a product.

Post caption:    {caption}
Product name:    {product}
Platform:        {platform}
Campaign vibe:   {category_description}

Rules:
- Create an atmospheric, evocative scene that matches the caption's mood and audience.
- Do NOT show any product, packaging, logo, or object that represents the product.
- Think: lifestyle photography, not product photography.
- End with: "cinematic, professional photography, sharp focus, 4k"

Return ONE plain sentence. No quotes. No markdown.

Example: "Peaceful morning jogger silhouette at sunrise on an empty coastal path, golden hour light, cinematic, professional photography, sharp focus, 4k"
"""

AI_EDITOR_PROMPT = """Edit this social media post based on the instruction.

Current caption:  {caption}
Current hashtags: {hashtags}
Platform:         {platform}
Day:              {day}
Instruction:      {instruction}

Return ONLY a raw JSON object — no markdown, no explanation:
{"caption": "...", "hashtags": ["#tag1", "#tag2"]}
"""
