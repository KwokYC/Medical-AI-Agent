"""FastAPI routes for claim operations."""

from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, File, Form

from backend.agents.export_agent import export_claim
from backend.agents.orchestrator import run_export, run_pipeline
from backend.db.database import get_claim, list_claims
from backend.models.claims import (
    ClaimApproveRequest,
    ClaimExportResponse,
    ClaimListResponse,
    ClaimUploadResponse,
)
from backend.services.claim_service import (
    approve_claim,
    create_claim,
    reject_claim,
    update_claim_status,
)
from backend.services.file_service import save_upload
from shared.constants import ClaimStatus

router = APIRouter(prefix="/api/claims", tags=["claims"])


@router.post("/upload", response_model=ClaimUploadResponse)
async def upload_claim(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """Upload a claim form (PDF/image) and start processing."""
    try:
        file_id, saved_path = await save_upload(file)
        claim = create_claim(file.filename or "unknown", saved_path)

        # Fire-and-forget the AI pipeline
        background_tasks.add_task(
            run_pipeline,
            claim_id=str(claim.id),
            file_path=saved_path,
            original_filename=file.filename or "unknown",
        )

        return ClaimUploadResponse(
            claim_id=claim.id,
            status=claim.status,
            message=f"Claim {claim.id} uploaded. Processing started.",
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=ClaimListResponse)
async def list_all_claims(limit: int = 50, offset: int = 0):
    """List all claims, newest first."""
    claims = list_claims(limit=limit, offset=offset)
    return ClaimListResponse(claims=claims, total=len(claims))


@router.get("/{claim_id}")
async def get_claim_by_id(claim_id: UUID):
    """Get a single claim by ID."""
    claim = get_claim(claim_id)
    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    return claim


@router.post("/{claim_id}/approve")
async def approve_claim_endpoint(claim_id: UUID, req: ClaimApproveRequest | None = None):
    """Approve a claim that's pending review."""
    claim = get_claim(claim_id)
    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    if claim.status not in (ClaimStatus.PENDING_REVIEW.value, ClaimStatus.VALIDATING.value):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot approve a claim in '{claim.status}' status",
        )

    updated = approve_claim(claim_id, corrections=req.corrections if req else None)
    return {
        "claim_id": str(claim_id),
        "status": updated.status if updated else "error",
        "message": "Claim approved",
    }


@router.post("/{claim_id}/reject")
async def reject_claim_endpoint(claim_id: UUID):
    """Reject a claim that's pending review."""
    claim = get_claim(claim_id)
    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    if claim.status not in (ClaimStatus.PENDING_REVIEW.value, ClaimStatus.VALIDATING.value):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot reject a claim in '{claim.status}' status",
        )

    updated = reject_claim(claim_id)
    return {
        "claim_id": str(claim_id),
        "status": updated.status if updated else "error",
        "message": "Claim rejected",
    }


@router.post("/{claim_id}/export", response_model=ClaimExportResponse)
async def export_claim_endpoint(claim_id: UUID, fmt: str = "x12"):
    """Export an approved claim to X12 837 or JSON format."""
    claim = get_claim(claim_id)
    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    if claim.status != ClaimStatus.APPROVED.value:
        raise HTTPException(
            status_code=400,
            detail=f"Can only export approved claims (current: {claim.status})",
        )

    content = export_claim(claim, fmt)
    return ClaimExportResponse(
        claim_id=claim.id,
        format=fmt,
        content=content,
    )
