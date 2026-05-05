"""Extraction Agent — sends OCR text to Claude to extract structured claim data."""

import json
import re

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from backend.config import ANTHROPIC_API_KEY, CLAUDE_MODEL
from shared.constants import CMS1500_FIELDS, UB04_FIELDS, ClaimFormType

EXTRACTION_SYSTEM_PROMPT = """You are a medical claims data extraction specialist.
Extract structured data from OCR output of a {form_type} claim form.

Return ONLY a JSON object with these fields (use empty string "" for truly missing values):

{{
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

Rules:
1. Extract exactly what appears — do not invent data
2. Dates in YYYY-MM-DD format; money as numbers without $
3. ICD-10 codes: letter + 2 digits + optional dot + 1-4 chars
4. CPT/HCPCS codes: 5 alphanumeric chars
5. Missing fields → "" for strings, 0.0 for numbers, [] for arrays
6. Return ONLY valid JSON, no markdown fences, no explanation
"""


def _clean_json(text: str) -> str:
    """Strip markdown fences and extract the JSON object."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    # Find the outermost {}
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start:end + 1]
    return text


def extract_claim_data(ocr_text: str, form_type: ClaimFormType) -> dict:
    """Send OCR text to Claude and return structured claim data as a dict."""
    if not ANTHROPIC_API_KEY:
        return _mock_extraction(form_type)

    fields = CMS1500_FIELDS if form_type == ClaimFormType.CMS1500 else UB04_FIELDS
    field_descriptions = "\n".join(f"  Box {k}: {v}" for k, v in list(fields.items())[:20])

    prompt = EXTRACTION_SYSTEM_PROMPT.format(
        form_type=form_type.value.upper(),
    ) + f"\nKey field mappings for {form_type.value.upper()}:\n{field_descriptions}"

    model = ChatAnthropic(
        model=CLAUDE_MODEL,
        api_key=ANTHROPIC_API_KEY,
        temperature=0,
        max_tokens=3000,
    )
    response = model.invoke([
        SystemMessage(content=prompt),
        HumanMessage(content=f"OCR TEXT:\n\n{ocr_text[:6000]}"),
    ])

    try:
        cleaned = _clean_json(str(response.content))
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return _mock_extraction(form_type)


def _mock_extraction(form_type: ClaimFormType) -> dict:
    """Return a minimal empty structure when extraction fails."""
    return {
        "patient_info": {}, "provider_info": {}, "insurance_info": {},
        "diagnosis_codes": [], "procedure_lines": [],
        "total_charge": 0.0, "amount_paid": 0.0,
    }
