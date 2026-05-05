"""OCR Agent — identifies form type and runs OCR processing."""

import re

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from backend.config import ANTHROPIC_API_KEY, CLAUDE_MODEL
from backend.services.ocr_service import process_document
from shared.constants import CMS1500_FIELDS, UB04_FIELDS, ClaimFormType


FORM_DETECTION_PROMPT = """You are a medical form classifier. Given the raw OCR text from a medical claim form, determine which form type it is.
Respond with ONLY one word: cms1500, ub04, or unknown.

Key indicators for CMS-1500:
- Fields numbered 1-33 in boxes
- Mention of "CMS-1500" or "HCFA-1500"
- Typical professional/outpatient claim layout
- Items like "insured's ID number", "patient's name", dates of service in box 24

Key indicators for UB-04:
- Fields numbered 1-81 as "form locators" (FL)
- Mention of "UB-04" or "CMS-1450"
- Revenue codes, type of bill, admission/discharge dates
- Hospital/institutional claim layout
"""

EXTRACTION_SYSTEM_PROMPT = """You are a medical claims data extraction specialist. Your task is to extract structured data from OCR output of a {form_type} claim form.

Return a JSON object with these fields (use empty string "" for missing values):

{{
    "form_type": "{form_type}",
    "patient_info": {{
        "name": "Last, First MI",
        "dob": "YYYY-MM-DD",
        "gender": "M/F",
        "address": {{"street": "", "city": "", "state": "", "zip_code": ""}},
        "insurance_id": "",
        "policy_number": "",
        "relationship_to_insured": "self/spouse/child/other"
    }},
    "provider_info": {{
        "name": "",
        "npi": "",
        "tax_id": "",
        "facility_type": "",
        "address": {{"street": "", "city": "", "state": "", "zip_code": ""}},
        "phone": ""
    }},
    "insurance_info": {{
        "payer_name": "",
        "payer_id": "",
        "plan_type": "",
        "group_number": "",
        "prior_authorization_number": ""
    }},
    "diagnosis_codes": [
        {{"code": "A00.0", "description": "", "pointer": 1}}
    ],
    "procedure_lines": [
        {{
            "line_number": 1,
            "date_from": "YYYY-MM-DD",
            "date_to": "YYYY-MM-DD",
            "place_of_service": "",
            "cpt_hcpcs_code": "",
            "modifier": "",
            "diagnosis_pointers": [1],
            "charges": 0.0,
            "units": 1,
            "rendering_provider_npi": ""
        }}
    ],
    "total_charge": 0.0,
    "amount_paid": 0.0
}}

Important fields for {form_type}:
{field_descriptions}

Rules:
1. Extract EXACTLY what you see — do not hallucinate or fill in defaults
2. For dates, use YYYY-MM-DD format
3. For monetary values, use numbers without $ signs
4. ICD-10 codes should match the pattern: letter + 2 digits + optional . + 1-4 digits
5. CPT codes are 5 digits
6. If a field is blank/missing, use empty string "" or 0.0
7. Return ONLY the JSON object, no explanation
"""


def identify_form_type(ocr_text: str) -> ClaimFormType:
    """Use Claude to identify whether this is a CMS-1500 or UB-04 form."""
    if not ANTHROPIC_API_KEY:
        return _heuristic_form_detection(ocr_text)

    model = ChatAnthropic(
        model=CLAUDE_MODEL,
        api_key=ANTHROPIC_API_KEY,
        temperature=0,
        max_tokens=10,
    )
    response = model.invoke([
        SystemMessage(content=FORM_DETECTION_PROMPT),
        HumanMessage(content=ocr_text[:3000]),
    ])
    content = str(response.content).strip().lower()
    if "ub04" in content or "ub-04" in content:
        return ClaimFormType.UB04
    elif "cms1500" in content or "cms-1500" in content:
        return ClaimFormType.CMS1500
    return ClaimFormType.UNKNOWN


def _heuristic_form_detection(text: str) -> ClaimFormType:
    """Simple keyword-based form detection when no API key is available."""
    text_upper = text.upper()
    ub04_score = len(re.findall(r"UB-?04|CMS-?1450|REVENUE CODE|TYPE OF BILL|ADMISSION DATE", text_upper))
    cms1500_score = len(re.findall(r"CMS-?1500|HCFA-?1500|INSURED.*ID|BOX \d{1,2}", text_upper))

    if ub04_score > cms1500_score:
        return ClaimFormType.UB04
    elif cms1500_score > 0:
        return ClaimFormType.CMS1500
    return ClaimFormType.UNKNOWN


def run_ocr(file_path: str) -> dict:
    """Run the full OCR pipeline: process document, identify form type, return result."""
    raw_text = process_document(file_path)
    form_type = identify_form_type(raw_text)
    return {
        "raw_text": raw_text,
        "form_type": form_type,
    }
