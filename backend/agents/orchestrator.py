"""LangGraph Orchestrator — state machine for the claim processing pipeline."""

import json
from datetime import datetime
from typing import Annotated, Any, Optional
from uuid import UUID

from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel, Field

from backend.agents.export_agent import export_claim
from backend.agents.extraction_agent import extract_claim_data
from backend.agents.ocr_agent import run_ocr
from backend.agents.validation_agent import has_failures, validate_claim
from backend.db.database import get_claim, save_claim
from backend.models.claims import (
    Claim,
    DiagnosisCode,
    InsuranceInfo,
    PatientInfo,
    ProcedureLine,
    ProviderInfo,
    ValidationIssue,
)
from shared.constants import ClaimFormType, ClaimStatus


class AgentState(BaseModel):
    """State shared across all LangGraph nodes."""
    claim_id: str = ""
    file_path: str = ""
    original_filename: str = ""

    # OCR results
    ocr_raw_text: str = ""
    form_type: str = ClaimFormType.UNKNOWN.value

    # Extracted data
    extracted_data: dict = Field(default_factory=dict)

    # Validation
    validation_issues: list[dict] = Field(default_factory=list)
    has_errors: bool = False

    # Final status
    status: str = ClaimStatus.UPLOADED.value
    message: str = ""


def _load_claim(state: AgentState) -> AgentState:
    """Load the claim from DB or create a new one."""
    if state.claim_id:
        try:
            claim = get_claim(UUID(state.claim_id))
            if claim:
                state.status = claim.status
                state.ocr_raw_text = claim.ocr_raw_text
                state.form_type = claim.form_type
        except (ValueError, KeyError):
            pass
    return state


def _save_claim_from_state(state: AgentState) -> None:
    """Persist current state to the claim in DB."""
    try:
        claim_id = UUID(state.claim_id)
    except (ValueError, KeyError):
        return

    claim = get_claim(claim_id)
    if claim is None:
        return

    claim.ocr_raw_text = state.ocr_raw_text
    claim.form_type = ClaimFormType(state.form_type)
    claim.status = ClaimStatus(state.status)

    # Merge extracted data into claim
    ed = state.extracted_data
    if ed:
        pi = ed.get("patient_info", {})
        if pi:
            claim.patient_info = PatientInfo(**pi)

        prov = ed.get("provider_info", {})
        if prov:
            claim.provider_info = ProviderInfo(**prov)

        ins = ed.get("insurance_info", {})
        if ins:
            claim.insurance_info = InsuranceInfo(**ins)

        for dx in ed.get("diagnosis_codes", []):
            claim.diagnosis_codes.append(DiagnosisCode(**dx))

        for pl in ed.get("procedure_lines", []):
            claim.procedure_lines.append(ProcedureLine(**pl))

        if ed.get("total_charge"):
            claim.total_charge = float(ed["total_charge"])
        if ed.get("amount_paid"):
            claim.amount_paid = float(ed["amount_paid"])

    claim.validation_issues = [
        ValidationIssue(**v) for v in state.validation_issues
    ]
    claim.updated_at = datetime.utcnow()
    save_claim(claim)


# ── Node Functions ──────────────────────────────────────────────

def ocr_node(state: AgentState) -> AgentState:
    """Run OCR on the uploaded file and identify form type."""
    state.status = ClaimStatus.OCR_PROCESSING.value
    result = run_ocr(state.file_path)
    state.ocr_raw_text = result["raw_text"]
    state.form_type = result["form_type"].value
    _save_claim_from_state(state)
    return state


def extraction_node(state: AgentState) -> AgentState:
    """Extract structured claim data using Claude."""
    state.status = ClaimStatus.EXTRACTED.value
    form_type = ClaimFormType(state.form_type)
    data = extract_claim_data(state.ocr_raw_text, form_type)
    state.extracted_data = data
    _save_claim_from_state(state)
    return state


def validation_node(state: AgentState) -> AgentState:
    """Validate the extracted claim data."""
    state.status = ClaimStatus.VALIDATING.value
    try:
        claim_id = UUID(state.claim_id)
        claim = get_claim(claim_id)
        if claim is None:
            state.validation_issues = [{"field": "claim", "severity": "fail", "message": "Claim not found"}]
            state.has_errors = True
            state.status = ClaimStatus.PENDING_REVIEW.value
            return state

        _save_claim_from_state(state)  # ensure latest extracted data is saved

        claim = get_claim(claim_id)  # re-read with merged data
        if claim is None:
            state.has_errors = True
            state.status = ClaimStatus.PENDING_REVIEW.value
            return state

        claim = validate_claim(claim)
        claim.status = ClaimStatus.VALIDATING
        claim.updated_at = datetime.utcnow()
        save_claim(claim)

        state.validation_issues = [v.model_dump() for v in claim.validation_issues]
        state.has_errors = has_failures(claim)
    except Exception as e:
        state.validation_issues = [{"field": "system", "severity": "fail", "message": str(e)}]
        state.has_errors = True
    _save_claim_from_state(state)
    return state


def review_router(state: AgentState) -> str:
    """Route to either PENDING_REVIEW (with human) or directly to APPROVED."""
    if state.has_errors:
        state.status = ClaimStatus.PENDING_REVIEW.value
        state.message = "Claim has validation issues — human review required"
        _save_claim_from_state(state)
        return "pending_review"
    state.status = ClaimStatus.APPROVED.value
    state.message = "Claim passed all validation checks"
    _save_claim_from_state(state)
    return "approved"


def export_node(state: AgentState) -> AgentState:
    """Export the approved claim."""
    state.status = ClaimStatus.EXPORTED.value
    try:
        claim = get_claim(UUID(state.claim_id))
        if claim:
            x12_output = export_claim(claim, "x12")
            state.message = f"Claim exported to X12 837 format ({len(x12_output)} chars)"
    except Exception as e:
        state.message = f"Export error: {e}"
    _save_claim_from_state(state)
    return state


# ── Build Graph ─────────────────────────────────────────────────

def build_orchestrator() -> CompiledStateGraph:
    """Build and return the LangGraph state machine."""
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("load", _load_claim)
    workflow.add_node("ocr", ocr_node)
    workflow.add_node("extraction", extraction_node)
    workflow.add_node("validation", validation_node)
    workflow.add_node("export", export_node)

    # Set entry point
    workflow.set_entry_point("load")

    # Define edges: load → ocr → extraction → validation → (review_router)
    workflow.add_edge("load", "ocr")
    workflow.add_edge("ocr", "extraction")
    workflow.add_edge("extraction", "validation")

    # Conditional routing after validation
    workflow.add_conditional_edges(
        "validation",
        review_router,
        {
            "pending_review": END,   # Pause here — frontend resumes manually
            "approved": "export",
        },
    )

    workflow.add_edge("export", END)

    return workflow.compile()


# Global orchestrator instance
_orchestrator: Optional[CompiledStateGraph] = None


def get_orchestrator() -> CompiledStateGraph:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = build_orchestrator()
    return _orchestrator


async def run_pipeline(claim_id: str, file_path: str, original_filename: str) -> dict:
    """Run the full claim processing pipeline."""
    graph = get_orchestrator()
    initial_state = AgentState(
        claim_id=claim_id,
        file_path=file_path,
        original_filename=original_filename,
        status=ClaimStatus.UPLOADED.value,
    )

    final_state = await graph.ainvoke(initial_state)

    # Collect results
    result_state = final_state if isinstance(final_state, dict) else final_state
    if hasattr(result_state, "model_dump"):
        result_state = result_state.model_dump()

    return {
        "claim_id": claim_id,
        "status": result_state.get("status", ""),
        "form_type": result_state.get("form_type", ""),
        "validation_issues": result_state.get("validation_issues", []),
        "has_errors": result_state.get("has_errors", False),
        "message": result_state.get("message", "Pipeline completed"),
    }


async def run_export(claim_id: str) -> dict:
    """Manually trigger export for an approved claim."""
    graph = get_orchestrator()
    state = AgentState(
        claim_id=claim_id,
        status=ClaimStatus.APPROVED.value,
    )
    final_state = await graph.ainvoke(state)
    result = final_state if isinstance(final_state, dict) else final_state.model_dump()
    claim = get_claim(UUID(claim_id))
    x12 = export_claim(claim, "x12") if claim else ""
    return {
        "claim_id": claim_id,
        "status": result.get("status", ""),
        "message": result.get("message", ""),
        "x12_content": x12,
    }
