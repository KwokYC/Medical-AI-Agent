"""Export Agent — converts approved claims to ANSI X12 837 format (EDI)."""

import json
from datetime import date, datetime
from textwrap import dedent

from backend.models.claims import Claim


def _date_edi(d: date | None) -> str:
    """Format date for EDI: CCYYMMDD."""
    if d is None:
        return ""
    if isinstance(d, str):
        d = date.fromisoformat(d)
    return d.strftime("%Y%m%d")


def export_to_x12_837(claim: Claim) -> str:
    """Convert a Claim to ANSI X12 837 Professional (005010X222A1) format."""
    now = datetime.utcnow()
    now_str = now.strftime("%Y%m%d")
    now_time = now.strftime("%H%M")

    segments: list[str] = []

    # ── Interchange Control Header ─────────────────────
    segments.append(f"ISA*00*          *00*          *ZZ*{claim.provider_info.tax_id or '000000000':15}*ZZ*{claim.insurance_info.payer_id or '00000':15}*{now_str}*{now_time}*^*00501*000000001*0*P*:~")

    # ── Functional Group Header ────────────────────────
    segments.append("GS*HC*SENDER*RECEIVER*{now_str}*{now_time}*1*X*005010X222A1~".format(now_str=now_str, now_time=now_time))

    # ── Transaction Set Header ─────────────────────────
    segments.append("ST*837*0001*005010X222A1~")

    # ── BHT: Beginning of Hierarchical Transaction ─────
    segments.append("BHT*0019*00*CLAIM{}*{date}*{time}*CH~".format(
        str(claim.id)[:8].upper(), date=now_str, time=now_time,
    ))

    # ── NM1: Submitter (Provider) ──────────────────────
    segments.append(f"NM1*41*2*{claim.provider_info.name.upper() or 'UNKNOWN'}*****46*{claim.provider_info.tax_id or ''}~")
    segments.append(f"PER*IC*{claim.provider_info.name}*TE*{claim.provider_info.phone or ''}~")

    # ── NM1: Receiver (Payer) ──────────────────────────
    segments.append(f"NM1*40*2*{claim.insurance_info.payer_name.upper() or 'UNKNOWN'}*****46*{claim.insurance_info.payer_id or ''}~")

    # ── HL: Billing Provider ───────────────────────────
    segments.append("HL*1**20*1~")
    segments.append(f"NM1*85*2*{claim.provider_info.name.upper() or 'UNKNOWN'}*****XX*{claim.provider_info.npi or ''}~")
    segments.append(f"N3*{claim.provider_info.address.street or ''}~")
    segments.append(f"N4*{claim.provider_info.address.city or ''}*{claim.provider_info.address.state or ''}*{claim.provider_info.address.zip_code or ''}~")
    segments.append(f"REF*EI*{claim.provider_info.tax_id or ''}~")

    # ── HL: Subscriber ─────────────────────────────────
    segments.append("HL*2*1*22*0~")
    segments.append(f"NM1*IL*1*{claim.patient_info.name.upper() or ''}*****MI*{claim.patient_info.insurance_id or ''}~")
    segments.append(f"N3*{claim.patient_info.address.street or ''}~")
    segments.append(f"N4*{claim.patient_info.address.city or ''}*{claim.patient_info.address.state or ''}*{claim.patient_info.address.zip_code or ''}~")
    segments.append(f"DMG*D8*{_date_edi(claim.patient_info.dob)}*{claim.patient_info.gender.upper() or ''}~")

    # ── Claim Information ──────────────────────────────
    segments.append(f"CLM*{str(claim.id)[:8].upper()}*{claim.total_charge:.2f}***{claim.form_type.value.upper():2}:B:1*Y*A*Y*Y~")

    # ── Diagnosis Codes ────────────────────────────────
    for i, dx in enumerate(claim.diagnosis_codes[:12]):
        qualifier = "ABK" if i == 0 else "ABF"
        segments.append(f"HI*{qualifier}:{dx.code.strip().upper()}~")

    # ── Service Lines ──────────────────────────────────
    for i, line in enumerate(claim.procedure_lines, start=1):
        segments.append(f"LX*{i}~")
        segments.append(f"SV1*HC:{line.cpt_hcpcs_code.strip()}:{line.modifier or ''}*{line.charges:.2f}*UN*{line.units}***{':'.join(str(p) for p in line.diagnosis_pointers) if line.diagnosis_pointers else '1'}~")
        segments.append(f"DTP*472*D8*{_date_edi(line.date_from)}~")

    # ── Transaction Set Trailer ────────────────────────
    segments.append(f"SE*{len(segments) + 1}*0001~")

    # ── Functional Group Trailer ───────────────────────
    segments.append("GE*1*1~")

    # ── Interchange Control Trailer ────────────────────
    segments.append("IEA*1*000000001~")

    return "\n".join(segments)


def export_to_json(claim: Claim) -> str:
    """Export claim as formatted JSON."""
    return json.dumps(claim.model_dump(), indent=2, default=str)


def export_claim(claim: Claim, fmt: str = "x12") -> str:
    """Export a claim in the requested format."""
    if fmt == "x12":
        return export_to_x12_837(claim)
    elif fmt == "json":
        return export_to_json(claim)
    else:
        raise ValueError(f"Unknown export format: {fmt}")
