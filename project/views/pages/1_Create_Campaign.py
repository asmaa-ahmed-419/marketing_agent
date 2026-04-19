# streamlit_app/pages/1_Create_Campaign.py
import time
import streamlit as st
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from utils import (
    inject_css, page_header, section_header, status_pill,
    api_get, api_post, render_image_area, post_card_html, sidebar_campaign_info,
)

st.set_page_config(page_title="Create Campaign", page_icon="✦", layout="wide")
inject_css()
sidebar_campaign_info()

# ── Session state ──────────────────────────────────────────────────────────────
for k, v in {
    "campaign_id":      None,
    "campaign_product": "",
    "categories":       [],
    "generated_cats":   set(),
}.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ══════════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS — must be defined before any rendering code calls them
# ══════════════════════════════════════════════════════════════════════════════

def _post_editor(campaign_id: str, post: dict):
    """Tabbed inline editor: caption/hashtags and image regeneration."""
    pid = post["id"]

    tab_text, tab_image = st.tabs(["Caption & hashtags", "Image"])

    with tab_text:
        instr = st.text_area(
            "Instruction",
            key              = f"txt_instr_{pid}",
            placeholder      = "e.g. make it more emotional, add urgency…",
            height           = 80,
            label_visibility = "collapsed",
        )
        if st.button("Apply", key=f"apply_txt_{pid}", type="primary"):
            if instr.strip():
                with st.spinner("Editing…"):
                    r = api_post(
                        f"/campaigns/{campaign_id}/posts/{pid}/edit",
                        json    = {"instruction": instr},
                        timeout = 120,
                    )
                if r and r.ok:
                    d = r.json()
                    st.success("Updated!")
                    st.markdown(
                        f'<div class="post-caption">{d.get("caption", "")}</div>',
                        unsafe_allow_html=True,
                    )
                elif r:
                    st.error(f"Error {r.status_code}: {r.text}")
            else:
                st.warning("Please enter an instruction.")

    with tab_image:
        img_instr = st.text_area(
            "Image instruction",
            key              = f"img_instr_{pid}",
            placeholder      = "e.g. dark moody background, outdoor scene…",
            height           = 80,
            label_visibility = "collapsed",
        )
        if st.button("Regenerate image", key=f"regen_{pid}"):
            with st.spinner("Queuing…"):
                r = api_post(
                    f"/campaigns/{campaign_id}/posts/{pid}/regenerate-image",
                    json    = {"instruction": img_instr},
                    timeout = 30,
                )
            if r and r.ok:
                st.success("Image regeneration queued.")
            elif r:
                st.error(f"Error {r.status_code}: {r.text}")


def _render_posts_grid(campaign_id: str, posts: list):
    """3-column grid of post cards, each with image and inline editor."""
    n    = min(3, len(posts))
    cols = st.columns(n, gap="medium")
    for i, post in enumerate(posts):
        with cols[i % n]:
            st.markdown(post_card_html(post), unsafe_allow_html=True)
            render_image_area(campaign_id, post)
            with st.expander("✏️  Edit", expanded=False):
                _post_editor(campaign_id, post)


# ══════════════════════════════════════════════════════════════════════════════
# STEP 1 — Campaign brief
# ══════════════════════════════════════════════════════════════════════════════

page_header("New Campaign", "Fill in your product brief and let the AI plan everything.")

with st.form("campaign_form", clear_on_submit=False):
    col_l, col_r = st.columns([3, 2], gap="large")

    with col_l:
        section_header("Product")
        product     = st.text_input("Product name", placeholder="e.g. Eco water bottle")
        description = st.text_area(
            "Description",
            placeholder = "What makes it special? Materials, features, story…",
            height      = 110,
        )
        audience = st.text_input(
            "Target audience",
            placeholder = "e.g. Gen Z eco-conscious shoppers",
        )

    with col_r:
        section_header("Campaign settings")
        duration   = st.slider("Duration (months)", 1, 12, 3)
        st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
        image_file = st.file_uploader(
            "Product photo (optional)",
            type = ["jpg", "jpeg", "png", "webp"],
            help = "When provided, FLUX.2-dev image-to-image is used so your product stays visually consistent across all ads.",
        )
        if image_file:
            st.image(image_file, caption="Preview", width="stretch")

    st.markdown("<div style='height:0.4rem'></div>", unsafe_allow_html=True)
    submitted = st.form_submit_button(
        "✦  Start Campaign", type="primary", width="stretch"
    )


if submitted:
    if not product.strip():
        st.error("Product name is required.")
        st.stop()

    with st.spinner("The AI is planning your campaign…"):
        files = (
            {"image": (image_file.name, image_file.getvalue(), image_file.type)}
            if image_file else None
        )
        res = api_post(
            "/campaigns",
            data  = {
                "product":     product,
                "description": description,
                "audience":    audience,
                "duration":    duration,
            },
            files = files,
        )

    if res and res.status_code == 200:
        data = res.json()
        st.session_state.campaign_id      = data["campaign_id"]
        st.session_state.campaign_product = product
        st.session_state.categories       = data["categories"]
        st.session_state.generated_cats   = set()
        badge = "  ·  🖼 Image-to-image enabled" if data.get("has_product_image") else ""
        st.success(
            f"Campaign created — {len(data['categories'])} categories planned{badge}"
        )
    elif res:
        st.error(f"Error {res.status_code}: {res.text}")
    st.rerun()


if not st.session_state.campaign_id:
    st.stop()

campaign_id = st.session_state.campaign_id

st.markdown(
    f'<div style="margin:1.5rem 0 0.5rem;"><span class="campaign-id">ID: {campaign_id}</span></div>',
    unsafe_allow_html=True,
)
st.markdown("<hr>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# STEP 2 — Select & trigger categories
# ══════════════════════════════════════════════════════════════════════════════

section_header("Generate posts")

cats    = st.session_state.categories
cat_map = {c["id"]: c["name"] for c in cats}

# Show category cards (fetch fresh status from API)
if cats:
    res_camp  = api_get(f"/campaigns/{campaign_id}")
    full_cats = (
        res_camp.json().get("categories", [])
        if res_camp and res_camp.ok
        else cats
    )
    card_cols = st.columns(min(3, len(full_cats)))
    for i, cat in enumerate(full_cats):
        with card_cols[i % 3]:
            st.markdown(f"""
            <div class="camp-card" style="margin-bottom:0.6rem;">
              <div style="display:flex;justify-content:space-between;
                          align-items:center;margin-bottom:0.4rem;">
                <span style="font-weight:600;color:#d4d8e8;font-size:0.9rem;">
                  {cat['name']}
                </span>
                {status_pill(cat.get('status', 'pending'))}
              </div>
              <div class="cat-description">{cat.get('description', '')}</div>
            </div>
            """, unsafe_allow_html=True)

st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

selected = st.multiselect(
    "Select categories to generate",
    options     = list(cat_map.keys()),
    format_func = lambda x: cat_map[x],
)

gen_col, _ = st.columns([2, 5])
with gen_col:
    if st.button("⚡  Generate Selected", type="primary", disabled=not selected):
        for cat_id in selected:
            r = api_post(
                f"/campaigns/{campaign_id}/categories/{cat_id}/generate",
                timeout = 10,
            )
            if r and r.status_code == 200:
                s = r.json().get("status")
                if s == "queued":
                    st.session_state.generated_cats.add(cat_id)
                    st.toast(f"'{cat_map[cat_id]}' queued!", icon="✅")
                elif s == "already_done":
                    st.session_state.generated_cats.add(cat_id)
                    st.toast(f"'{cat_map[cat_id]}' already done", icon="ℹ️")
                elif s == "already_running":
                    st.toast(f"'{cat_map[cat_id]}' already running…", icon="🔄")

if not st.session_state.generated_cats:
    st.stop()

st.markdown("<hr>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# STEP 3 — Live status + posts
# ══════════════════════════════════════════════════════════════════════════════

section_header("Live results")

top_row = st.columns([6, 1])
with top_row[1]:
    auto_refresh = st.toggle("Auto", value=True, help="Refresh every 8 seconds")

status_bar   = st.empty()
content_area = st.empty()

res = api_get(f"/campaigns/{campaign_id}/status", timeout=5)
if res and res.ok:
    cats_status = res.json().get("categories", [])
    icons       = {"pending": "⏳", "running": "🔄", "done": "✅", "failed": "❌"}

    # Status pills row
    pills = "  ".join(
        f'{icons.get(c["status"], "?")} '
        f'<span style="color:#8b92a8;font-size:0.83rem;">{c["name"]}</span>'
        f'&nbsp;{status_pill(c["status"])}'
        for c in cats_status
        if c["id"] in st.session_state.generated_cats
    )
    status_bar.markdown(
        f'<div style="padding:0.6rem 0;display:flex;gap:1.2rem;flex-wrap:wrap;">'
        f'{pills}</div>',
        unsafe_allow_html=True,
    )

    # Posts per category
    with content_area.container():
        for cat in cats_status:
            if cat["id"] not in st.session_state.generated_cats:
                continue
            if cat["status"] == "pending":
                continue

            r2    = api_get(f"/campaigns/{campaign_id}/categories/{cat['id']}/posts", timeout=5)
            posts = r2.json().get("posts", []) if r2 and r2.ok else []

            if not posts:
                st.markdown(
                    f'<div class="camp-card">'
                    f'<span style="color:#4a5070;font-size:0.85rem;">'
                    f'🔄 Generating {cat["name"]}…</span></div>',
                    unsafe_allow_html=True,
                )
                continue

            done_icon = "✅" if cat["status"] == "done" else "🔄"
            with st.expander(
                f"{done_icon}  {cat['name']}  —  {len(posts)} posts",
                expanded=True,
            ):
                _render_posts_grid(campaign_id, posts)

else:
    st.warning("Cannot reach the server. Make sure the FastAPI backend is running.")

if auto_refresh:
    time.sleep(8)
    st.rerun()
