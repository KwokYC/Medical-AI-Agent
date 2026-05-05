"""Claim card component for displaying a single claim summary."""

import streamlit as st


def render_claim_card(claim: dict) -> None:
    """Render a clickable claim summary card."""
    status_colors = {
        "uploaded": "#6c757d",
        "ocr_processing": "#17a2b8",
        "extracted": "#007bff",
        "validating": "#ffc107",
        "pending_review": "#fd7e14",
        "approved": "#28a745",
        "rejected": "#dc3545",
        "exported": "#6f42c1",
    }

    status = claim.get("status", "unknown")
    color = status_colors.get(status, "#6c757d")
    patient_name = claim.get("patient_info", {}).get("name", "Unknown Patient")
    total = claim.get("total_charge", 0)

    st.markdown(f"""
    <div style="
        border: 2px solid {color};
        border-radius: 8px;
        padding: 12px;
        margin: 8px 0;
        background: #1e1e1e;
    ">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <strong>{patient_name}</strong>
            <span style="color: {color}; font-weight: bold; text-transform: uppercase;">
                {status}
            </span>
        </div>
        <div style="color: #888; font-size: 0.9em;">
            Total: ${total:,.2f} | Form: {claim.get('form_type', 'unknown').upper()}
        </div>
        <div style="color: #666; font-size: 0.8em;">
            ID: {claim.get('id', '')[:8]}...
        </div>
    </div>
    """, unsafe_allow_html=True)
