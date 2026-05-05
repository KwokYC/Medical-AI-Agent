"""Pydantic data models for medical claims."""

from datetime import date, datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from shared.constants import ClaimFormType, ClaimStatus, ValidationSeverity


# ── Address ────────────────────────────────────────────────
class Address(BaseModel):
    street: str = ""
    city: str = ""
    state: str = ""
    zip_code: str = ""


# ── Patient ────────────────────────────────────────────────
class PatientInfo(BaseModel):
    name: str = ""
    dob: Optional[date] = None
    gender: str = ""
    address: Address = Field(default_factory=Address)
    insurance_id: str = ""
    policy_number: str = ""
    relationship_to_insured: str = ""


# ── Provider ───────────────────────────────────────────────
class ProviderInfo(BaseModel):
    name: str = ""
    npi: str = ""
    tax_id: str = ""
    facility_type: str = ""
    address: Address = Field(default_factory=Address)
    phone: str = ""


# ── Insurance ──────────────────────────────────────────────
class InsuranceInfo(BaseModel):
    payer_name: str = ""
    payer_id: str = ""
    plan_type: str = ""
    group_number: str = ""
    prior_authorization_number: str = ""


# ── Diagnosis / Procedure ──────────────────────────────────
class DiagnosisCode(BaseModel):
    code: str
    description: str = ""
    pointer: Optional[int] = None  # Links to service line


class ProcedureLine(BaseModel):
    line_number: int = 1
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    place_of_service: str = ""
    cpt_hcpcs_code: str = ""
    modifier: str = ""
    diagnosis_pointers: list[int] = Field(default_factory=list)
    charges: float = 0.0
    units: int = 1
    rendering_provider_npi: str = ""


# ── Validation ─────────────────────────────────────────────
class ValidationIssue(BaseModel):
    field: str
    severity: ValidationSeverity
    message: str
    suggested_fix: str = ""


# ── Main Claim ─────────────────────────────────────────────
class Claim(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    form_type: ClaimFormType = ClaimFormType.UNKNOWN
    status: ClaimStatus = ClaimStatus.UPLOADED

    patient_info: PatientInfo = Field(default_factory=PatientInfo)
    provider_info: ProviderInfo = Field(default_factory=ProviderInfo)
    insurance_info: InsuranceInfo = Field(default_factory=InsuranceInfo)

    diagnosis_codes: list[DiagnosisCode] = Field(default_factory=list)
    procedure_lines: list[ProcedureLine] = Field(default_factory=list)

    total_charge: float = 0.0
    amount_paid: float = 0.0
    balance_due: float = 0.0

    validation_issues: list[ValidationIssue] = Field(default_factory=list)

    ocr_raw_text: str = ""
    original_filename: str = ""
    file_path: str = ""

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True


# ── API Request / Response ─────────────────────────────────
class ClaimUploadResponse(BaseModel):
    claim_id: UUID
    status: ClaimStatus
    message: str


class ClaimListResponse(BaseModel):
    claims: list[Claim]
    total: int


class ClaimApproveRequest(BaseModel):
    corrections: dict[str, str] = Field(default_factory=dict)


class ClaimExportResponse(BaseModel):
    claim_id: UUID
    format: str
    content: str
