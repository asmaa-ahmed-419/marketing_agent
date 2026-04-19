# streamlit_app/pages/3_Campaign_Details.py
import streamlit as st
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from utils import (
    inject_css, page_header, section_header, status_pill,
    api_get, api_post, render_image_area, post_card_html,
)

st.set_page_config(page_title="Campaign Details", page_icon="⟡", layout="wide")
inject_css()


# ══════════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS — defined at the top so they exist when rendering code runs
# ══════════════════════════════════════════════════════════════════════════════

def _caption_editor(campaign_id: str, post: dict):
    """Inline editor for caption and hashtags."""
    pid   = post["id"]
    instr = st.text_area(
        "Instruction",
        key              = f"cap_instr_{pid}",
        placeholder      = "e.g. more emotional, shorter, add urgency…",
        height           = 75,
        label_visibility = "collapsed",
    )
    if st.button("Apply", key=f"cap_apply_{pid}", type="primary"):
        if not instr.strip():
            st.warning("Please enter an instruction.")
            return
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
                f'<div class="post-caption" style="margin-top:0.5rem;">'
                f'{d.get("caption", "")}</div>',
                unsafe_allow_html=True,
            )
        elif r:
            st.error(f"Error {r.status_code}: {r.text}")


def _image_editor(campaign_id: str, post: dict):
    """Inline editor for image regeneration with optional instruction."""
    pid = post["id"]

    # Show current visual description if available
    if post.get("visual_description"):
        st.markdown(
            f'<div style="color:#4a5070;font-size:0.78rem;font-style:italic;'
            f'margin-bottom:0.6rem;padding:0.5rem 0.7rem;background:#13151c;'
            f'border-radius:6px;border:1px solid #1e2130;">'
            f'{post["visual_description"]}</div>',
            unsafe_allow_html=True,
        )

    img_instr = st.text_area(
        "Image instruction (optional)",
        key              = f"img_instr_{pid}",
        placeholder      = "e.g. dark moody studio, outdoor nature, close-up detail…",
        height           = 75,
        label_visibility = "collapsed",
    )
    if st.button("Regenerate image", key=f"img_regen_{pid}"):
        with st.spinner("Queuing…"):
            r = api_post(
                f"/campaigns/{campaign_id}/posts/{pid}/regenerate-image",
                json    = {"instruction": img_instr},
                timeout = 30,
            )
        if r and r.ok:
            st.success("Image regeneration queued — refresh to see result.")
        elif r:
            st.error(f"Error {r.status_code}: {r.text}")


def _render_full_post_card(campaign_id: str, post: dict):
    """Full post card with text, image, and tabbed editor."""
    pid = post["id"]

    st.markdown(post_card_html(post), unsafe_allow_html=True)
    render_image_area(campaign_id, post)

    with st.expander("✏️  Edit", expanded=False):
        tab_cap, tab_img = st.tabs(["Caption / Hashtags", "Image"])
        with tab_cap:
            _caption_editor(campaign_id, post)
        with tab_img:
            _image_editor(campaign_id, post)


def _render_category(campaign_id: str, cat: dict):
    """Render one category block: description, plan viewer, plan editor, posts."""
    cat_id     = cat["id"]
    cat_name   = cat["name"]
    cat_status = cat.get("status", "pending")
    desc       = cat.get("description", "")
    plan       = cat.get("plan", [])

    # Header row: description + status pill
    st.markdown(f"""
    <div style="display:flex;justify-content:space-between;
                align-items:flex-start;margin-bottom:0.8rem;">
      <div class="cat-description" style="flex:1;">{desc or "No description."}</div>
      <div style="margin-left:1rem;">{status_pill(cat_status)}</div>
    </div>
    """, unsafe_allow_html=True)

    # ── Day plan viewer ────────────────────────────────────────────────────────
    if plan:
        with st.expander("📋  View day plan", expanded=False):
            plan_cols = st.columns(min(3, len(plan)))
            for j, day in enumerate(plan):
                with plan_cols[j % 3]:
                    st.markdown(f"""
                    <div class="camp-card" style="padding:0.9rem 1rem;">
                      <div class="post-day">Day {day.get('day', '?')}</div>
                      <div class="post-platform">{day.get('platform', '')}</div>
                      <div style="color:#8b92a8;font-size:0.8rem;margin-bottom:0.3rem;
                                  font-weight:500;">{day.get('goal', '')}</div>
                      <div style="color:#5a6280;font-size:0.78rem;
                                  line-height:1.5;">{day.get('idea', '')}</div>
                    </div>
                    """, unsafe_allow_html=True)

    # ── Plan editor ────────────────────────────────────────────────────────────
    with st.expander("✏️  Edit plan with AI", expanded=False):
        plan_instr = st.text_area(
            "Instruction",
            key         = f"plan_instr_{cat_id}",
            placeholder = (
                "e.g. Change day 2 to LinkedIn, make all goals more aggressive, "
                "add a day 4 for Instagram Stories…"
            ),
            height           = 85,
            label_visibility = "collapsed",
        )
        if st.button("Update plan", key=f"plan_upd_{cat_id}", type="primary"):
            if not plan_instr.strip():
                st.warning("Please enter an instruction.")
            else:
                with st.spinner("Updating plan…"):
                    r = api_post(
                        f"/campaigns/{campaign_id}/categories/{cat_id}/edit-plan",
                        json    = {"instruction": plan_instr},
                        timeout = 120,
                    )
                if r and r.ok:
                    st.success("Plan updated. Status reset to pending — re-generate to apply.")
                    st.rerun()
                elif r:
                    st.error(f"Error {r.status_code}: {r.text}")

    # ── Generate button (if pending) ───────────────────────────────────────────
    if cat_status == "pending":
        gen_col, _ = st.columns([2, 5])
        with gen_col:
            if st.button(f"⚡  Generate posts", key=f"gen_{cat_id}", type="primary"):
                r = api_post(
                    f"/campaigns/{campaign_id}/categories/{cat_id}/generate",
                    timeout = 10,
                )
                if r and r.ok:
                    st.success("Queued! Refresh to see posts.")
                    st.rerun()
                elif r:
                    st.error(f"Error {r.status_code}: {r.text}")
        return   # don't try to render posts yet

    if cat_status == "running":
        st.info("🔄 Still generating — refresh the page to see new posts.")

    # ── Posts ──────────────────────────────────────────────────────────────────
    r2    = api_get(f"/campaigns/{campaign_id}/categories/{cat_id}/posts", timeout=8)
    posts = r2.json().get("posts", []) if r2 and r2.ok else []

    if not posts:
        st.caption("No posts yet.")
        return

    section_header(f"{len(posts)} posts")
    n    = min(3, len(posts))
    cols = st.columns(n, gap="medium")
    for i, post in enumerate(posts):
        with cols[i % n]:
            _render_full_post_card(campaign_id, post)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE RENDERING
# ══════════════════════════════════════════════════════════════════════════════

# ── Campaign selector ──────────────────────────────────────────────────────────
default_id  = st.session_state.get("details_campaign_id", "")
campaign_id = st.text_input(
    "Campaign ID",
    value            = default_id,
    placeholder      = "Paste a campaign ID, or open one from History",
    label_visibility = "collapsed",
)

if not campaign_id.strip():
    page_header("Campaign Details", "Open a campaign from History, or paste its ID above.")
    st.stop()

campaign_id = campaign_id.strip()

# ── Load campaign ──────────────────────────────────────────────────────────────
res = api_get(f"/campaigns/{campaign_id}")
if not res:
    st.stop()
if res.status_code == 404:
    st.error("Campaign not found.")
    st.stop()
if not res.ok:
    st.error(f"Error {res.status_code}: {res.text}")
    st.stop()

campaign   = res.json()
categories = campaign.get("categories", [])

# ── Header ─────────────────────────────────────────────────────────────────────
page_header(campaign["product"], campaign.get("description", ""))

header_cols = st.columns(4)
header_cols[0].metric("Audience",   campaign["audience"])
header_cols[1].metric("Duration",   f"{campaign['duration']} months")
header_cols[2].metric("Categories", len(categories))
header_cols[3].metric("Status",     campaign["status"])

if campaign.get("product_image_path"):
    with st.expander("🖼  Product photo"):
        try:
            st.image(campaign["product_image_path"], width=280)
        except Exception:
            st.caption("File not accessible from this machine.")

st.markdown("<hr>", unsafe_allow_html=True)

# ── Categories ─────────────────────────────────────────────────────────────────
section_header("Categories")

STATUS_ICON = {"pending": "⏳", "running": "🔄", "done": "✅", "failed": "❌"}

if not categories:
    st.warning("No categories found for this campaign.")
    st.stop()

for cat in categories:
    icon = STATUS_ICON.get(cat.get("status", "pending"), "❓")
    with st.expander(
        f"{icon}  **{cat['name']}**",
        expanded = cat.get("status") in ("done", "running"),
    ):
        _render_category(campaign_id, cat)

# ── Add new category ───────────────────────────────────────────────────────────
st.markdown("<hr>", unsafe_allow_html=True)
section_header("Add a category")

with st.expander("＋  Add new category manually", expanded=False):
    nc_col1, nc_col2 = st.columns(2)
    with nc_col1:
        new_cat_name = st.text_input(
            "Category name", key="new_cat_name",
            placeholder = "e.g. Influencer Collab",
        )
    with nc_col2:
        new_cat_desc = st.text_input(
            "Description", key="new_cat_desc",
            placeholder = "Short description of this category's angle",
        )
    if st.button("Add category", key="add_cat", type="primary"):
        if not new_cat_name.strip():
            st.warning("Category name is required.")
        else:
            r = api_post(
                f"/campaigns/{campaign_id}/categories",
                json    = {"name": new_cat_name, "description": new_cat_desc},
                timeout = 15,
            )
            if r and r.ok:
                st.success(f"Category '{new_cat_name}' added.")
                st.rerun()
            elif r:
                st.error(f"Error {r.status_code}: {r.text}")

# ── Refresh ────────────────────────────────────────────────────────────────────
st.markdown("<hr>", unsafe_allow_html=True)
if st.button("↺  Refresh", type="secondary"):
    st.rerun()
