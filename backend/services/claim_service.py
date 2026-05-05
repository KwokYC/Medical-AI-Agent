"""Claim CRUD service — bridges routers and database."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from backend.db.database import delete_claim, get_claim, list_claims, save_claim
from backend.models.claims import Claim
from shared.constants import ClaimStatus


def create_claim(original_filename: str, file_path: str) -> Claim:
    """Create a new claim in UPLOADED status."""
    claim = Claim(
        original_filename=original_filename,
        file_path=file_path,
        status=ClaimStatus.UPLOADED,
    )
    save_claim(claim)
    return claim


def update_claim_status(claim_id: UUID, status: ClaimStatus) -> Optional[Claim]:
    """Update just the status of a claim."""
    claim = get_claim(claim_id)
    if claim is None:
        return None
    claim.status = status
    claim.updated_at = datetime.utcnow()
    save_claim(claim)
    return claim


def approve_claim(claim_id: UUID, corrections: dict[str, str] | None = None) -> Optional[Claim]:
    """Approve a claim after human review, optionally with corrections."""
    claim = get_claim(claim_id)
    if claim is None:
        return None
    claim.status = ClaimStatus.APPROVED
    claim.updated_at = datetime.utcnow()
    save_claim(claim)
    return claim


def reject_claim(claim_id: UUID) -> Optional[Claim]:
    """Reject a claim after human review."""
    claim = get_claim(claim_id)
    if claim is None:
        return None
    claim.status = ClaimStatus.REJECTED
    claim.updated_at = datetime.utcnow()
    save_claim(claim)
    return claim
