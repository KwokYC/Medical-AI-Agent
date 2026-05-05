"""Validation Agent — scrubs claims for errors, missing fields, and coding issues."""

import re
from datetime import date

from backend.models.claims import (
    Claim,
    DiagnosisCode,
    PatientInfo,
    ProcedureLine,
    ProviderInfo,
    ValidationIssue,
)
from shared.constants import CPT_CODE_RANGES, ICD10_PATTERN, ValidationSeverity


def validate_claim(claim: Claim) -> Claim:
    """Run all validation checks on a claim. Returns the claim with validation_issues populated."""
    claim.validation_issues = []

    _validate_patient_info(claim)
    _validate_provider_info(claim)
    _validate_diagnosis_codes(claim)
    _validate_procedure_lines(claim)
    _validate_totals(claim)

    return claim


def _validate_patient_info(claim: Claim) -> None:
    p = claim.patient_info
    if not p.name or not p.name.strip():
        claim.validation_issues.append(ValidationIssue(
            field="patient_info.name",
            severity=ValidationSeverity.FAIL,
            message="Patient name is required",
            suggested_fix="Enter patient last and first name",
        ))
    if not p.dob:
        claim.validation_issues.append(ValidationIssue(
            field="patient_info.dob",
            severity=ValidationSeverity.FAIL,
            message="Patient date of birth is required",
            suggested_fix="Enter patient date of birth (MM/DD/YYYY)",
        ))
    elif isinstance(p.dob, date) and p.dob > date.today():
        claim.validation_issues.append(ValidationIssue(
            field="patient_info.dob",
            severity=ValidationSeverity.FAIL,
            message="Patient date of birth cannot be in the future",
        ))
    if not p.insurance_id and not p.policy_number:
        claim.validation_issues.append(ValidationIssue(
            field="patient_info.insurance_id",
            severity=ValidationSeverity.WARN,
            message="No insurance ID or policy number provided",
            suggested_fix="Enter the patient's insurance ID from their card",
        ))


def _validate_provider_info(claim: Claim) -> None:
    p = claim.provider_info
    if not p.name or not p.name.strip():
        claim.validation_issues.append(ValidationIssue(
            field="provider_info.name",
            severity=ValidationSeverity.FAIL,
            message="Provider name is required",
        ))
    npi = p.npi.strip()
    if npi and not re.match(r"^\d{10}$", npi):
        claim.validation_issues.append(ValidationIssue(
            field="provider_info.npi",
            severity=ValidationSeverity.FAIL,
            message=f"NPI must be exactly 10 digits, got '{npi}'",
            suggested_fix="Verify the 10-digit National Provider Identifier",
        ))
    if not npi:
        claim.validation_issues.append(ValidationIssue(
            field="provider_info.npi",
            severity=ValidationSeverity.WARN,
            message="NPI is missing — required for claim submission",
        ))


def _validate_diagnosis_codes(claim: Claim) -> None:
    if not claim.diagnosis_codes:
        claim.validation_issues.append(ValidationIssue(
            field="diagnosis_codes",
            severity=ValidationSeverity.FAIL,
            message="At least one diagnosis code is required",
        ))
        return

    for dc in claim.diagnosis_codes:
        code = dc.code.strip().upper()
        if not code:
            claim.validation_issues.append(ValidationIssue(
                field="diagnosis_codes",
                severity=ValidationSeverity.FAIL,
                message="Empty diagnosis code found",
            ))
        elif not re.match(r"^[A-Z]\d{2}", code):
            claim.validation_issues.append(ValidationIssue(
                field=f"diagnosis_code.{code}",
                severity=ValidationSeverity.FAIL,
                message=f"'{code}' is not a valid ICD-10-CM format (should start with letter + 2 digits)",
                suggested_fix="Check the ICD-10-CM code format (e.g., E11.9, I10, J45.909)",
            ))


def _validate_procedure_lines(claim: Claim) -> None:
    if not claim.procedure_lines:
        claim.validation_issues.append(ValidationIssue(
            field="procedure_lines",
            severity=ValidationSeverity.FAIL,
            message="At least one procedure/service line is required",
        ))
        return

    for line in claim.procedure_lines:
        cpt = line.cpt_hcpcs_code.strip()
        if not cpt:
            claim.validation_issues.append(ValidationIssue(
                field=f"procedure_line_{line.line_number}.cpt_hcpcs_code",
                severity=ValidationSeverity.FAIL,
                message=f"CPT/HCPCS code missing for line {line.line_number}",
            ))
        elif not re.match(r"^\d{5}$|^[A-Z]\d{4}$", cpt):
            claim.validation_issues.append(ValidationIssue(
                field=f"procedure_line_{line.line_number}.cpt_hcpcs_code",
                severity=ValidationSeverity.FAIL,
                message=f"'{cpt}' is not a valid CPT/HCPCS code format",
                suggested_fix="CPT codes are 5 digits; HCPCS codes are 1 letter + 4 digits",
            ))

        if line.charges <= 0:
            claim.validation_issues.append(ValidationIssue(
                field=f"procedure_line_{line.line_number}.charges",
                severity=ValidationSeverity.WARN,
                message=f"Charge amount is zero or missing for line {line.line_number}",
            ))

        if not line.date_from:
            claim.validation_issues.append(ValidationIssue(
                field=f"procedure_line_{line.line_number}.date_from",
                severity=ValidationSeverity.FAIL,
                message=f"Service date is required for line {line.line_number}",
            ))

        if not line.diagnosis_pointers:
            claim.validation_issues.append(ValidationIssue(
                field=f"procedure_line_{line.line_number}.diagnosis_pointers",
                severity=ValidationSeverity.WARN,
                message=f"No diagnosis pointers linked to line {line.line_number}",
                suggested_fix="Link this service to at least one diagnosis code",
            ))


def _validate_totals(claim: Claim) -> None:
    line_total = sum(line.charges for line in claim.procedure_lines)
    if claim.total_charge > 0 and abs(claim.total_charge - line_total) > 0.01:
        claim.validation_issues.append(ValidationIssue(
            field="total_charge",
            severity=ValidationSeverity.WARN,
            message=f"Total charge ({claim.total_charge}) does not match sum of line charges ({line_total})",
        ))
    elif claim.total_charge == 0 and line_total > 0:
        claim.total_charge = line_total


def has_failures(claim: Claim) -> bool:
    """Check if any validation issues have FAIL severity."""
    return any(v.severity == ValidationSeverity.FAIL for v in claim.validation_issues)
