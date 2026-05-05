"""Review page — human-in-the-loop claim approval."""

import httpx
import streamlit as st

BACKEND_URL = "http://localhost:8000"

st.title("✅ Review & Approve Claims")
st.markdown("Claims requiring human review before submission.")

try:
    response = httpx.get(f"{BACKEND_URL}/api/claims/", params={"limit": 200}, timeout=10)
    claims = response.json().get("claims", []) if response.status_code == 200 else []
except Exception:
    claims = []

# Filter to claims needing review
review_claims = [
    c for c in claims
    if c.get("status") in ("pending_review", "validating", "extracted")
]

if not review_claims:
    st.info("No claims pending review. All caught up!")
else:
    for claim in review_claims:
        claim_id = claim.get("id", "")
        with st.expander(
            f"{claim.get('patient_info', {}).get('name', 'Unknown Patient')} — "
            f"${claim.get('total_charge', 0):,.2f} — "
            f"{claim.get('original_filename', '')}",
            expanded=False,
        ):
            col1, col2 = st.columns(2)

            with col1:
                st.markdown("### Extracted Data")
                st.json({
                    "patient_info": claim.get("patient_info", {}),
                    "provider_info": claim.get("provider_info", {}),
                    "insurance_info": claim.get("insurance_info", {}),
                    "diagnosis_codes": claim.get("diagnosis_codes", []),
                    "procedure_lines": claim.get("procedure_lines", []),
                    "total_charge": claim.get("total_charge", 0),
                })

            with col2:
                st.markdown("### Validation Issues")
                issues = claim.get("validation_issues", [])
                if issues:
                    for issue in issues:
                        sev = issue.get("severity", "warn")
                        field = issue.get("field", "")
                        msg = issue.get("message", "")
                        fix = issue.get("suggested_fix", "")
                        if sev == "fail":
                            st.error(f"**{field}**: {msg}")
                        else:
                            st.warning(f"**{field}**: {msg}")
                        if fix:
                            st.caption(f"Suggest: {fix}")
                else:
                    st.success("No validation issues — ready to approve")

                st.markdown("### OCR Preview")
                st.text_area(
                    "Raw OCR Text",
                    claim.get("ocr_raw_text", "")[:2000],
                    height=200,
                    disabled=True,
                )

            # Actions
            st.divider()
            action_col1, action_col2, action_col3 = st.columns(3)

            with action_col1:
                if st.button(f"✅ Approve", key=f"approve_{claim_id}", type="primary", use_container_width=True):
                    try:
                        resp = httpx.post(f"{BACKEND_URL}/api/claims/{claim_id}/approve", timeout=10)
                        if resp.status_code == 200:
                            st.success("Claim approved!")
                            st.rerun()
                        else:
                            st.error(f"Failed: {resp.text}")
                    except Exception as e:
                        st.error(f"Error: {e}")

            with action_col2:
                if st.button(f"❌ Reject", key=f"reject_{claim_id}", use_container_width=True):
                    try:
                        resp = httpx.post(f"{BACKEND_URL}/api/claims/{claim_id}/reject", timeout=10)
                        if resp.status_code == 200:
                            st.success("Claim rejected.")
                            st.rerun()
                        else:
                            st.error(f"Failed: {resp.text}")
                    except Exception as e:
                        st.error(f"Error: {e}")

            with action_col3:
                if claim.get("status") == "approved":
                    if st.button(f"📤 Export X12", key=f"export_{claim_id}", use_container_width=True):
                        try:
                            resp = httpx.post(
                                f"{BACKEND_URL}/api/claims/{claim_id}/export",
                                params={"fmt": "x12"},
                                timeout=10,
                            )
                            if resp.status_code == 200:
                                data = resp.json()
                                st.download_button(
                                    "Download X12 837 EDI",
                                    data.get("content", ""),
                                    f"claim_{claim_id[:8]}.x12",
                                    "text/plain",
                                )
                                st.code(data.get("content", "")[:500], language="text")
                            else:
                                st.error(f"Export failed: {resp.text}")
                        except Exception as e:
                            st.error(f"Error: {e}")
