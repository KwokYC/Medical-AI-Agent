"""Streamlit main entry point for the Medical Claims AI Agent."""

import streamlit as st

st.set_page_config(
    page_title="Medical Claims AI Agent",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Navigation
pages = {
    "Upload Claims": [
        st.Page("pages/upload.py", title="Upload New Claim", icon="📤"),
    ],
    "Review": [
        st.Page("pages/dashboard.py", title="Claims Dashboard", icon="📊"),
        st.Page("pages/review.py", title="Review & Approve", icon="✅"),
    ],
}

pg = st.navigation(pages)
st.sidebar.markdown("# 🏥 Medical Claims AI")
st.sidebar.markdown("Automated claim form processing, validation, and export.")
st.sidebar.divider()
st.sidebar.caption("Powered by Claude + LangGraph")

pg.run()
