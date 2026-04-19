# streamlit_app/Home.py
import streamlit as st
from utils import inject_css, page_header

st.set_page_config(
    page_title = "Campaign Studio",
    page_icon  = "✦",
    layout     = "wide",
    initial_sidebar_state = "expanded",
)
inject_css()

st.markdown("<br>", unsafe_allow_html=True)
page_header("Campaign Studio", "AI-powered social media campaigns — from brief to images.")

st.markdown("""
<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:1rem;margin:2rem 0;">
  <div class="camp-card">
    <div style="font-size:1.4rem;margin-bottom:0.6rem;">✦</div>
    <div style="font-weight:600;color:#d4d8e8;margin-bottom:0.3rem;">Plan</div>
    <div style="color:#5a6280;font-size:0.85rem;line-height:1.6;">
      Describe your product. The AI selects the best marketing categories and builds a day-by-day content plan.
    </div>
  </div>
  <div class="camp-card">
    <div style="font-size:1.4rem;margin-bottom:0.6rem;">◈</div>
    <div style="font-weight:600;color:#d4d8e8;margin-bottom:0.3rem;">Generate</div>
    <div style="color:#5a6280;font-size:0.85rem;line-height:1.6;">
      One click per category. Posts, hashtags, CTAs and ad images are created automatically in the background.
    </div>
  </div>
  <div class="camp-card">
    <div style="font-size:1.4rem;margin-bottom:0.6rem;">⟡</div>
    <div style="font-weight:600;color:#d4d8e8;margin-bottom:0.3rem;">Refine</div>
    <div style="color:#5a6280;font-size:0.85rem;line-height:1.6;">
      Edit any post, plan, or image with plain English. The AI rewrites and regenerates instantly.
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div style="background:linear-gradient(135deg,rgba(245,166,35,0.07),rgba(245,166,35,0.02));
            border:1px solid rgba(245,166,35,0.15);border-radius:12px;
            padding:1.3rem 1.6rem;margin-top:0.5rem;">
  <div style="font-size:0.7rem;font-weight:600;letter-spacing:0.12em;text-transform:uppercase;
              color:#f5a623;margin-bottom:0.7rem;">Quick start</div>
  <div style="color:#8b92a8;font-size:0.88rem;line-height:2;">
    1. Open <strong style="color:#c0c5d8;">Create Campaign</strong> in the sidebar<br>
    2. Enter your product details — optionally upload a photo for image-to-image ad generation<br>
    3. Select categories and click <strong style="color:#c0c5d8;">Generate Posts</strong><br>
    4. Posts and images appear live as the AI creates them
  </div>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("""
    <div style="padding:0.8rem 0.2rem 0.4rem;">
      <div style="font-size:1rem;font-weight:600;color:#d4d8e8;">Campaign Studio</div>
      <div style="font-size:0.75rem;color:#4a5070;margin-top:0.2rem;">AI Marketing Generator</div>
    </div>
    """, unsafe_allow_html=True)
