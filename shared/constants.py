"""Shared constants for medical claims processing."""

from enum import Enum


class ClaimStatus(str, Enum):
    UPLOADED = "uploaded"
    OCR_PROCESSING = "ocr_processing"
    EXTRACTED = "extracted"
    VALIDATING = "validating"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPORTED = "exported"


class ClaimFormType(str, Enum):
    CMS1500 = "cms1500"
    UB04 = "ub04"
    UNKNOWN = "unknown"


class ValidationSeverity(str, Enum):
    PASS = "pass"
    WARN = "warn"
    FAIL = "fail"


# CMS-1500 form fields (Box numbers → field names)
CMS1500_FIELDS = {
    "1": "insurance_type",           # Medicare/Medicaid/Tricare/Other
    "1a": "insured_id_number",
    "2": "patient_name",
    "3": "patient_dob",
    "4": "insured_name",
    "5": "patient_address",
    "6": "patient_relationship_to_insured",
    "7": "insured_address",
    "8": "patient_marital_status",
    "9": "other_insured_name",
    "10": "patient_condition_related_to",
    "11": "insured_policy_group_number",
    "12": "patient_signature",
    "13": "insured_signature",
    "14": "date_of_current_illness",
    "15": "other_date",
    "16": "dates_patient_unable_to_work",
    "17": "referring_provider_name",
    "18": "hospitalization_dates",
    "19": "additional_claim_info",
    "20": "outside_lab",
    "21": "diagnosis_codes",
    "22": "medicaid_resubmission",
    "23": "prior_authorization_number",
    "24a": "service_date_from",
    "24b": "place_of_service",
    "24c": "type_of_service",
    "24d": "procedures_services",
    "24e": "diagnosis_pointer",
    "24f": "charges",
    "24g": "days_or_units",
    "24h": "epsdt_family_plan",
    "24i": "id_qualifier",
    "24j": "rendering_provider_npi",
    "25": "federal_tax_id",
    "26": "patient_account_number",
    "27": "accept_assignment",
    "28": "total_charge",
    "29": "amount_paid",
    "30": "balance_due",
    "31": "signature_of_physician",
    "32": "service_facility_location",
    "33": "billing_provider_info",
}

# UB-04 form fields (Field locator numbers)
UB04_FIELDS = {
    "1": "provider_name_address",
    "2": "pay_to_name_address",
    "3a": "patient_control_number",
    "3b": "medical_record_number",
    "4": "type_of_bill",
    "5": "federal_tax_number",
    "6": "statement_covers_period",
    "7": "reserved",
    "8": "patient_name",
    "9": "patient_address",
    "10": "patient_birthdate",
    "11": "patient_sex",
    "12": "admission_date",
    "13": "admission_hour",
    "14": "admission_type",
    "15": "admission_source",
    "16": "discharge_hour",
    "17": "patient_status",
    "18-28": "condition_codes",
    "29": "accident_state",
    "30": "reserved",
    "31-34": "occurrence_codes_and_dates",
    "35-36": "occurrence_span_codes",
    "37": "reserved",
    "38": "responsible_party_name",
    "39-41": "value_codes_and_amounts",
    "42": "revenue_code",
    "43": "revenue_description",
    "44": "hcpcs_rate_hipps_code",
    "45": "service_date",
    "46": "service_units",
    "47": "total_charges",
    "48": "non_covered_charges",
    "49": "reserved",
    "50": "payer_identification",
    "51": "health_plan_id",
    "52": "release_of_information",
    "53": "assignment_of_benefits",
    "54": "prior_payments",
    "55": "estimated_amount_due",
    "56": "national_provider_identifier",
    "57": "other_provider_id",
    "58": "insured_name",
    "59": "patient_relationship_to_insured",
    "60": "insured_unique_id",
    "61": "insured_group_name",
    "62": "insurance_group_number",
    "63": "treatment_authorization_codes",
    "64": "document_control_number",
    "65": "employer_name",
    "66": "diagnosis_version_qualifier",
    "67": "principal_diagnosis_code",
    "68-75": "other_diagnosis_codes",
    "76": "attending_provider_npi",
    "77": "operating_provider_npi",
    "78": "other_provider_npi",
    "79": "other_provider_npi_2",
    "80": "remarks",
    "81": "code_code_qualifier",
}

# Common ICD-10 code patterns for validation
ICD10_PATTERN = r"^[A-Z]\d{2}(\.\d{1,4})?[A-Za-z0-9]?$"

# Common CPT code ranges
CPT_CODE_RANGES = {
    "evaluation_management": ("99202", "99499"),
    "anesthesiology": ("00100", "01999"),
    "surgery": ("10000", "69999"),
    "radiology": ("70000", "79999"),
    "pathology_lab": ("80000", "89999"),
    "medicine": ("90000", "99199"),
}

# Common payer IDs
PAYERS = {
    "MEDICARE": "MCR",
    "MEDICAID": "MCD",
    "BLUE_CROSS": "BCBS",
    "AETNA": "AET",
    "CIGNA": "CIG",
    "UNITED_HEALTHCARE": "UHC",
    "HUMANA": "HUM",
    "TRICARE": "TRI",
}
