# streamlit_app/pages/2_Campaign_History.py
import streamlit as st
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from utils import inject_css, page_header, section_header, status_pill, api_get

st.set_page_config(page_title="Campaign History", page_icon="◈", layout="wide")
inject_css()

page_header("History", "All your past and active campaigns.")

# ── Load ───────────────────────────────────────────────────────────────────────
res = api_get("/campaigns")
if not res:
    st.error("Cannot reach the API server.")
    st.stop()
if not res.ok:
    st.error(f"Error {res.status_code}: {res.text}")
    st.stop()

campaigns = res.json().get("campaigns", [])

if not campaigns:
    st.markdown("""
    <div style="text-align:center;padding:4rem 2rem;">
      <div style="font-size:2rem;margin-bottom:1rem;">✦</div>
      <div style="color:#4a5070;font-size:0.9rem;">No campaigns yet.</div>
      <div style="color:#3a3f55;font-size:0.82rem;margin-top:0.3rem;">
        Go to <strong style="color:#8b92a8;">Create Campaign</strong> to get started.
      </div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# ── Stats row ──────────────────────────────────────────────────────────────────
total = len(campaigns)
done  = sum(1 for c in campaigns if c["status"] == "done")
cols  = st.columns(3)
cols[0].metric("Total campaigns", total)
cols[1].metric("Completed", done)
cols[2].metric("In progress", total - done)

st.markdown("<hr>", unsafe_allow_html=True)
section_header(f"{total} campaign{'s' if total != 1 else ''}")

# ── Campaign list ──────────────────────────────────────────────────────────────
for c in campaigns:
    pill = status_pill(c["status"])
    created = c.get("created_at","")[:10]

    with st.container():
        st.markdown(f"""
        <div class="camp-card" style="display:flex;justify-content:space-between;align-items:flex-start;">
          <div style="flex:1;">
            <div style="display:flex;align-items:center;gap:0.7rem;margin-bottom:0.3rem;">
              <span style="font-weight:600;color:#d4d8e8;font-size:1rem;">{c["product"]}</span>
              {pill}
            </div>
            <div style="color:#5a6280;font-size:0.82rem;margin-bottom:0.4rem;">
              {c.get("audience","—")}  ·  {c.get("duration","?")} months  ·  {created}
            </div>
            <div class="campaign-id">{c["id"]}</div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        btn_col, _ = st.columns([1, 6])
        with btn_col:
            if st.button("Open →", key=f"open_{c['id']}"):
                st.session_state["details_campaign_id"] = c["id"]
                st.switch_page("pages/3_Campaign_Details.py")

        st.markdown("<div style='height:0.1rem'></div>", unsafe_allow_html=True)

# ── Refresh ────────────────────────────────────────────────────────────────────
st.markdown("<hr>", unsafe_allow_html=True)
if st.button("↺  Refresh", type="secondary"):
    st.rerun()
