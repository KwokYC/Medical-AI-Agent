"""Form viewer component — side-by-side display of form image and extracted data."""

import streamlit as st


def render_side_by_side(file_path: str, claim: dict) -> None:
    """Show the uploaded form next to the extracted structured data."""
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Original Form")
        ext = file_path.split(".")[-1].lower()
        if ext in ("png", "jpg", "jpeg"):
            st.image(file_path, use_container_width=True)
        elif ext == "pdf":
            st.info("PDF viewer not available — download to view")
            st.caption(file_path)
        else:
            st.caption(f"File: {file_path}")

    with col2:
        st.subheader("Extracted Data")
        sections = {
            "Patient Info": claim.get("patient_info", {}),
            "Provider Info": claim.get("provider_info", {}),
            "Insurance Info": claim.get("insurance_info", {}),
            "Diagnosis Codes": claim.get("diagnosis_codes", []),
            "Procedure Lines": claim.get("procedure_lines", []),
            "Financials": {
                "total_charge": claim.get("total_charge", 0),
                "amount_paid": claim.get("amount_paid", 0),
                "balance_due": claim.get("balance_due", 0),
            },
        }

        for section_name, data in sections.items():
            with st.expander(section_name, expanded=(section_name == "Patient Info")):
                st.json(data)
