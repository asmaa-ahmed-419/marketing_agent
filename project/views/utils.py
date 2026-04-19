# streamlit_app/utils.py
"""
Shared helpers for all Streamlit pages.
  - inject_css()       — dark editorial theme with amber accents
  - API helpers        — _get() / _post() / _fetch_image()
  - Card components    — post_card(), category_badge(), status_pill()
"""

import tempfile
import requests
import streamlit as st

BASE_URL = "http://127.0.0.1:8000"


# ── Global CSS ─────────────────────────────────────────────────────────────────

def inject_css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=DM+Mono:wght@400;500&family=Playfair+Display:wght@700&display=swap');

    /* ── Base ── */
    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    /* ── Page background ── */
    .stApp {
        background: #0d0f14;
    }

    .block-container {
        padding-top: 2rem !important;
        max-width: 1200px;
    }

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {
        background: #13151c !important;
        border-right: 1px solid #1e2130;
    }
    [data-testid="stSidebar"] .stMarkdown p {
        color: #8b92a8;
        font-size: 0.82rem;
    }

    /* ── Page title ── */
    .page-title {
        font-family: 'Playfair Display', serif;
        font-size: 2.4rem;
        font-weight: 700;
        color: #f0f2f8;
        letter-spacing: -0.5px;
        margin-bottom: 0.2rem;
        line-height: 1.2;
    }
    .page-subtitle {
        color: #5a6280;
        font-size: 0.95rem;
        margin-bottom: 2rem;
        font-weight: 400;
    }

    /* ── Section headers ── */
    .section-header {
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #f5a623;
        margin: 2rem 0 1rem 0;
    }

    /* ── Streamlit headings override ── */
    h1 { font-family: 'Playfair Display', serif !important; color: #f0f2f8 !important; }
    h2 { font-family: 'DM Sans', sans-serif !important; font-weight: 600 !important; color: #d4d8e8 !important; font-size: 1.2rem !important; }
    h3 { font-family: 'DM Sans', sans-serif !important; font-weight: 500 !important; color: #c0c5d8 !important; font-size: 1rem !important; }

    /* ── Inputs ── */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {
        background: #181b25 !important;
        border: 1px solid #262a38 !important;
        border-radius: 8px !important;
        color: #e0e4f0 !important;
        font-family: 'DM Sans', sans-serif !important;
        font-size: 0.9rem !important;
        transition: border-color 0.2s;
    }
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: #f5a623 !important;
        box-shadow: 0 0 0 2px rgba(245,166,35,0.15) !important;
    }
    .stTextInput label, .stTextArea label, .stSelectbox label,
    .stSlider label, .stFileUploader label, .stMultiSelect label {
        color: #8b92a8 !important;
        font-size: 0.82rem !important;
        font-weight: 500 !important;
        letter-spacing: 0.03em !important;
    }

    /* ── Select / Multiselect ── */
    .stMultiSelect > div, .stSelectbox > div {
        background: #181b25 !important;
    }
    [data-baseweb="select"] > div {
        background: #181b25 !important;
        border-color: #262a38 !important;
        border-radius: 8px !important;
    }
    [data-baseweb="tag"] {
        background: rgba(245,166,35,0.18) !important;
        color: #f5a623 !important;
        border-radius: 4px !important;
    }

    /* ── Slider ── */
    .stSlider [data-baseweb="slider"] [role="slider"] {
        background: #f5a623 !important;
        border-color: #f5a623 !important;
    }
    .stSlider [data-testid="stTickBar"] {
        color: #3a3f55 !important;
    }

    /* ── Primary button ── */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #f5a623 0%, #e8920f 100%) !important;
        color: #0d0f14 !important;
        font-weight: 600 !important;
        border: none !important;
        border-radius: 8px !important;
        padding: 0.55rem 1.4rem !important;
        font-size: 0.88rem !important;
        letter-spacing: 0.02em !important;
        transition: opacity 0.2s, transform 0.1s !important;
        box-shadow: 0 2px 12px rgba(245,166,35,0.25) !important;
    }
    .stButton > button[kind="primary"]:hover {
        opacity: 0.9 !important;
        transform: translateY(-1px) !important;
    }

    /* ── Secondary button ── */
    .stButton > button[kind="secondary"],
    .stButton > button {
        background: #181b25 !important;
        color: #c0c5d8 !important;
        border: 1px solid #262a38 !important;
        border-radius: 8px !important;
        font-size: 0.88rem !important;
        transition: border-color 0.2s, color 0.2s !important;
    }
    .stButton > button:hover {
        border-color: #f5a623 !important;
        color: #f5a623 !important;
    }

    /* ── Expander ── */
    .streamlit-expanderHeader {
        background: #181b25 !important;
        border: 1px solid #1e2130 !important;
        border-radius: 8px !important;
        color: #c0c5d8 !important;
        font-size: 0.88rem !important;
        font-weight: 500 !important;
    }
    .streamlit-expanderContent {
        background: #13151c !important;
        border: 1px solid #1e2130 !important;
        border-top: none !important;
        border-radius: 0 0 8px 8px !important;
    }

    /* ── Metrics ── */
    [data-testid="metric-container"] {
        background: #181b25;
        border: 1px solid #1e2130;
        border-radius: 10px;
        padding: 1rem 1.2rem !important;
    }
    [data-testid="metric-container"] label {
        color: #5a6280 !important;
        font-size: 0.75rem !important;
        text-transform: uppercase;
        letter-spacing: 0.08em;
    }
    [data-testid="metric-container"] [data-testid="stMetricValue"] {
        color: #f0f2f8 !important;
        font-size: 1.3rem !important;
        font-weight: 600 !important;
    }

    /* ── Alerts ── */
    .stSuccess { background: rgba(34,197,94,0.1) !important; border-color: rgba(34,197,94,0.3) !important; color: #86efac !important; border-radius: 8px !important; }
    .stError   { background: rgba(239,68,68,0.1)  !important; border-color: rgba(239,68,68,0.3)  !important; color: #fca5a5 !important; border-radius: 8px !important; }
    .stWarning { background: rgba(245,158,11,0.1) !important; border-color: rgba(245,158,11,0.3) !important; color: #fcd34d !important; border-radius: 8px !important; }
    .stInfo    { background: rgba(99,102,241,0.1)  !important; border-color: rgba(99,102,241,0.3)  !important; color: #a5b4fc !important; border-radius: 8px !important; }

    /* ── Divider ── */
    hr { border-color: #1e2130 !important; margin: 1.5rem 0 !important; }

    /* ── File uploader ── */
    [data-testid="stFileUploader"] {
        background: #181b25 !important;
        border: 1.5px dashed #262a38 !important;
        border-radius: 10px !important;
        transition: border-color 0.2s;
    }
    [data-testid="stFileUploader"]:hover {
        border-color: #f5a623 !important;
    }

    /* ── Caption / helper text ── */
    .stCaption, [data-testid="stCaptionContainer"] p {
        color: #4a5070 !important;
        font-size: 0.8rem !important;
    }

    /* ── Custom card ── */
    .camp-card {
        background: #181b25;
        border: 1px solid #1e2130;
        border-radius: 12px;
        padding: 1.2rem 1.4rem;
        margin-bottom: 0.8rem;
        transition: border-color 0.2s;
    }
    .camp-card:hover { border-color: #2e3450; }

    /* ── Status pill ── */
    .pill {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 99px;
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.05em;
        text-transform: uppercase;
    }
    .pill-pending  { background: rgba(90,100,130,0.2);   color: #8b92a8; }
    .pill-running  { background: rgba(99,102,241,0.15);  color: #a5b4fc; }
    .pill-done     { background: rgba(34,197,94,0.12);   color: #86efac; }
    .pill-failed   { background: rgba(239,68,68,0.12);   color: #fca5a5; }
    .pill-ready    { background: rgba(245,166,35,0.15);  color: #f5a623; }

    /* ── Post card ── */
    .post-card {
        background: #181b25;
        border: 1px solid #1e2130;
        border-radius: 12px;
        padding: 1.1rem 1.2rem;
        height: 100%;
    }
    .post-day {
        font-size: 0.7rem;
        font-weight: 600;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        color: #f5a623;
        margin-bottom: 0.3rem;
    }
    .post-platform {
        display: inline-block;
        background: rgba(245,166,35,0.1);
        color: #f5a623;
        border-radius: 4px;
        padding: 1px 8px;
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.04em;
        margin-bottom: 0.6rem;
    }
    .post-caption {
        color: #c8ccde;
        font-size: 0.88rem;
        line-height: 1.6;
        margin-bottom: 0.7rem;
    }
    .post-tags {
        color: #4a6080;
        font-size: 0.75rem;
        font-family: 'DM Mono', monospace;
        margin-bottom: 0.5rem;
    }
    .post-meta {
        display: flex;
        gap: 8px;
        margin-top: 0.5rem;
        flex-wrap: wrap;
    }
    .post-badge {
        background: #13151c;
        border: 1px solid #1e2130;
        border-radius: 4px;
        padding: 1px 7px;
        font-size: 0.68rem;
        color: #5a6280;
        font-family: 'DM Mono', monospace;
    }

    /* ── Category description ── */
    .cat-description {
        color: #5a6280;
        font-size: 0.83rem;
        margin-top: 0.3rem;
        margin-bottom: 0.8rem;
        font-style: italic;
    }

    /* ── Campaign summary card ── */
    .summary-label {
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        color: #4a5070;
        margin-bottom: 0.15rem;
    }
    .summary-value {
        color: #d4d8e8;
        font-size: 0.95rem;
        font-weight: 500;
    }

    /* ── Toggle ── */
    .stCheckbox label, [data-testid="stToggle"] label {
        color: #8b92a8 !important;
        font-size: 0.85rem !important;
    }

    /* ── Spinner ── */
    .stSpinner > div { border-top-color: #f5a623 !important; }

    /* ── ID code display ── */
    .campaign-id {
        font-family: 'DM Mono', monospace;
        font-size: 0.75rem;
        color: #4a5070;
        background: #13151c;
        border: 1px solid #1e2130;
        border-radius: 6px;
        padding: 3px 10px;
        display: inline-block;
    }

    /* hide streamlit branding */
    #MainMenu, footer, header { visibility: hidden; }
    </style>
    """, unsafe_allow_html=True)


# ── Page header helper ─────────────────────────────────────────────────────────

def page_header(title: str, subtitle: str = ""):
    st.markdown(f'<div class="page-title">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="page-subtitle">{subtitle}</div>', unsafe_allow_html=True)


def section_header(text: str):
    st.markdown(f'<div class="section-header">{text}</div>', unsafe_allow_html=True)


def status_pill(status: str) -> str:
    return f'<span class="pill pill-{status}">{status}</span>'


# ── HTTP helpers ───────────────────────────────────────────────────────────────

def api_post(path, data=None, files=None, json=None, timeout=180):
    try:
        return requests.post(f"{BASE_URL}{path}", data=data, files=files,
                             json=json, timeout=timeout)
    except requests.exceptions.ConnectionError:
        st.error("⚠️ Cannot reach the API server. Make sure FastAPI is running on port 8000.")
        return None
    except requests.exceptions.Timeout:
        st.error("⚠️ Request timed out.")
        return None
    except requests.exceptions.RequestException as exc:
        st.error(f"Request failed: {exc}")
        return None


def api_get(path, timeout=10):
    try:
        return requests.get(f"{BASE_URL}{path}", timeout=timeout)
    except requests.exceptions.RequestException:
        return None


def fetch_image_bytes(campaign_id: str, post_id: str):
    """Fetch image from API and write to a temp file. Returns path or None."""
    res = api_get(f"/campaigns/{campaign_id}/posts/{post_id}/image", timeout=12)
    if res and res.status_code == 200:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
        tmp.write(res.content)
        tmp.close()
        return tmp.name
    return None


# ── Reusable post card (HTML) ──────────────────────────────────────────────────

def post_card_html(post: dict) -> str:
    """Render post text content as a styled HTML card string."""
    day      = post.get("day", "?")
    platform = post.get("platform", "")
    caption  = post.get("caption", "—")
    tags     = "  ".join(post.get("hashtags", []))
    cta      = post.get("call_to_action", "")
    tone     = post.get("tone", "")
    ctype    = post.get("content_type", "")
    time_val = post.get("time", "")

    badges = ""
    for b in filter(None, [tone, ctype, time_val]):
        badges += f'<span class="post-badge">{b}</span>'

    cta_html = f'<div style="margin-top:0.6rem;padding:0.5rem 0.7rem;background:#13151c;border-left:2px solid #f5a623;border-radius:0 4px 4px 0;font-size:0.8rem;color:#8b92a8;">{cta}</div>' if cta else ""

    return f"""
    <div class="post-card">
      <div class="post-day">Day {day}</div>
      <div class="post-platform">{platform}</div>
      <div class="post-caption">{caption}</div>
      {cta_html}
      <div class="post-tags">{tags}</div>
      <div class="post-meta">{badges}</div>
    </div>
    """


# ── Image status display ───────────────────────────────────────────────────────

def render_image_area(campaign_id: str, post: dict):
    img_status = post.get("image_status", "pending")
    if img_status == "done":
        path = fetch_image_bytes(campaign_id, post["id"])
        if path:
            st.image(path, width="stretch")
        else:
            st.caption("Image unavailable")
    elif img_status == "running":
        st.markdown("""
        <div style="background:#181b25;border:1px dashed #262a38;border-radius:8px;
                    padding:2rem;text-align:center;color:#4a5070;font-size:0.82rem;">
            🎨 Generating image…
        </div>""", unsafe_allow_html=True)
    elif img_status == "failed":
        st.markdown("""
        <div style="background:rgba(239,68,68,0.06);border:1px solid rgba(239,68,68,0.2);
                    border-radius:8px;padding:1rem;text-align:center;
                    color:#fca5a5;font-size:0.82rem;">
            ❌ Image generation failed
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="background:#13151c;border:1px dashed #1e2130;border-radius:8px;
                    padding:2rem;text-align:center;color:#3a3f55;font-size:0.82rem;">
            ⏳ Image queued
        </div>""", unsafe_allow_html=True)


# ── Sidebar campaign info ──────────────────────────────────────────────────────

def sidebar_campaign_info():
    cid = st.session_state.get("campaign_id")
    if not cid:
        return
    with st.sidebar:
        st.markdown("---")
        st.markdown('<p style="font-size:0.7rem;text-transform:uppercase;letter-spacing:0.1em;color:#4a5070;font-weight:600;">Active Campaign</p>', unsafe_allow_html=True)
        st.markdown(f'<div class="campaign-id">{cid[:18]}…</div>', unsafe_allow_html=True)
        product = st.session_state.get("campaign_product", "")
        if product:
            st.markdown(f'<p style="color:#8b92a8;font-size:0.85rem;margin-top:0.4rem;">{product}</p>', unsafe_allow_html=True)
