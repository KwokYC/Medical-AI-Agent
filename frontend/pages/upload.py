"""Upload page — submit claim forms for AI processing."""

import time

import httpx
import streamlit as st

BACKEND_URL = "http://localhost:8000"

st.title("📤 Upload Claim Form")
st.markdown("Upload a medical claim form (CMS-1500, UB-04) or supporting document for AI processing.")

uploaded_file = st.file_uploader(
    "Choose a claim form",
    type=["pdf", "png", "jpg", "jpeg", "tiff", "tif"],
    help="Supported: PDF, PNG, JPG, TIFF (max 20MB)",
)

if uploaded_file:
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("Preview")
        if uploaded_file.type == "application/pdf":
            st.info("PDF uploaded — processing with OCR + text extraction")
            st.download_button(
                "Download uploaded file",
                uploaded_file.getvalue(),
                uploaded_file.name,
            )
        else:
            st.image(uploaded_file, use_container_width=True)

    with col2:
        st.subheader("Processing Options")
        process = st.button("🚀 Process Claim", type="primary", use_container_width=True)

        if process:
            with st.spinner("Uploading and processing claim..."):
                try:
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                    response = httpx.post(
                        f"{BACKEND_URL}/api/claims/upload",
                        files=files,
                        timeout=60,
                    )
                    if response.status_code == 200:
                        data = response.json()
                        st.success(f"Claim uploaded! ID: `{data['claim_id']}`")
                        st.info(f"Status: {data.get('status', 'processing')}")

                        # Poll for status updates
                        st.divider()
                        st.caption("⏳ Processing in background — check the Dashboard for updates")

                        with st.spinner("Waiting for processing to complete..."):
                            claim_id = data["claim_id"]
                            for _ in range(30):  # Poll up to 30 times
                                time.sleep(2)
                                check = httpx.get(f"{BACKEND_URL}/api/claims/{claim_id}")
                                if check.status_code == 200:
                                    claim = check.json()
                                    current_status = claim.get("status", "")
                                    st.caption(f"Current status: **{current_status}**")

                                    if current_status in ("pending_review", "approved", "exported"):
                                        st.success(f"Processing complete! Status: `{current_status}`")
                                        st.switch_page("pages/dashboard.py")
                                        break
                                time.sleep(2)
                    else:
                        st.error(f"Upload failed: {response.text}")
                except httpx.ConnectError:
                    st.error("Cannot connect to backend. Make sure it's running on localhost:8000")
                except Exception as e:
                    st.error(f"Error: {e}")

st.divider()
st.caption("Supported form types: CMS-1500 (professional claims) and UB-04 (institutional claims)")
