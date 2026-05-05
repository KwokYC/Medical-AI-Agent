"""Dashboard page — overview of all claims."""

import httpx
import pandas as pd
import streamlit as st

BACKEND_URL = "http://localhost:8000"

st.title("📊 Claims Dashboard")

# Refresh button
col1, col2 = st.columns([3, 1])
with col2:
    refresh = st.button("🔄 Refresh", use_container_width=True)

try:
    response = httpx.get(f"{BACKEND_URL}/api/claims/", params={"limit": 200}, timeout=10)
    if response.status_code == 200:
        claims = response.json().get("claims", [])
    else:
        claims = []
except httpx.ConnectError:
    st.warning("Cannot connect to backend. Make sure it's running on localhost:8000")
    claims = []
except Exception as e:
    st.error(f"Error: {e}")
    claims = []

if not claims:
    st.info("No claims found. Upload a claim form to get started.")
else:
    # Build table data
    rows = []
    for c in claims:
        status = c.get("status", "unknown")
        status_emoji = {
            "uploaded": "📥",
            "ocr_processing": "🔍",
            "extracted": "📋",
            "validating": "✅",
            "pending_review": "⏳",
            "approved": "🟢",
            "rejected": "🔴",
            "exported": "📤",
        }.get(status, "❓")

        rows.append({
            "ID": c.get("id", "")[:8] + "...",
            "File": c.get("original_filename", ""),
            "Form Type": c.get("form_type", "").upper(),
            "Status": f"{status_emoji} {status}",
            "Patient": c.get("patient_info", {}).get("name", "N/A"),
            "Total Charge": f"${c.get('total_charge', 0):,.2f}",
            "Issues": len(c.get("validation_issues", [])),
            "Updated": c.get("updated_at", "")[:19],
        })

    df = pd.DataFrame(rows)

    # Filters
    status_filter = st.multiselect(
        "Filter by status",
        ["uploaded", "ocr_processing", "extracted", "validating", "pending_review", "approved", "rejected", "exported"],
        default=["pending_review", "approved"],
    )
    if status_filter:
        df = df[df["Status"].str.contains("|".join(status_filter))]

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "ID": "Claim ID",
            "Status": st.column_config.TextColumn("Status"),
        },
    )

    # View claim detail
    st.divider()
    selected_id = st.selectbox("Select a claim to view details:", [c.get("id", "") for c in claims])

    if selected_id:
        try:
            detail = httpx.get(f"{BACKEND_URL}/api/claims/{selected_id}", timeout=10)
            if detail.status_code == 200:
                claim = detail.json()

                st.subheader(f"Claim Details: `{selected_id[:8]}...`")

                tabs = st.tabs(["Patient", "Provider", "Insurance", "Procedures", "Validation", "Raw OCR"])

                with tabs[0]:
                    pi = claim.get("patient_info", {})
                    st.json(pi)

                with tabs[1]:
                    prov = claim.get("provider_info", {})
                    st.json(prov)

                with tabs[2]:
                    ins = claim.get("insurance_info", {})
                    st.json(ins)

                with tabs[3]:
                    proc_lines = claim.get("procedure_lines", [])
                    diag = claim.get("diagnosis_codes", [])
                    st.metric("Total Charge", f"${claim.get('total_charge', 0):,.2f}")
                    st.metric("Amount Paid", f"${claim.get('amount_paid', 0):,.2f}")
                    if proc_lines:
                        st.dataframe(pd.DataFrame(proc_lines), use_container_width=True, hide_index=True)
                    if diag:
                        st.caption("Diagnosis Codes")
                        st.dataframe(pd.DataFrame(diag), use_container_width=True, hide_index=True)

                with tabs[4]:
                    issues = claim.get("validation_issues", [])
                    if issues:
                        for issue in issues:
                            sev = issue.get("severity", "warn")
                            if sev == "fail":
                                st.error(f"**{issue.get('field', '')}**: {issue.get('message', '')}")
                            elif sev == "warn":
                                st.warning(f"**{issue.get('field', '')}**: {issue.get('message', '')}")
                            else:
                                st.info(f"**{issue.get('field', '')}**: {issue.get('message', '')}")
                    else:
                        st.success("No validation issues")

                with tabs[5]:
                    st.text_area("OCR Raw Text", claim.get("ocr_raw_text", ""), height=300)
        except Exception as e:
            st.error(f"Error loading claim detail: {e}")
