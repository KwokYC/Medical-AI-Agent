"""Generate a sample CMS-1500 form as a PNG for testing the AI pipeline."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def create_sample_cms1500(output_path: str = "sample_cms1500.png") -> None:
    """Generate a realistic-looking CMS-1500 claim form as an image."""
    width, height = 1200, 1600
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)

    # Try to use a standard font, fallback to default
    try:
        font_title = ImageFont.truetype("Arial", 16)
        font = ImageFont.truetype("Arial", 14)
        font_small = ImageFont.truetype("Arial", 12)
    except OSError:
        font_title = ImageFont.load_default()
        font = ImageFont.load_default()
        font_small = ImageFont.load_default()

    # Form title
    draw.text((30, 20), "HEALTH INSURANCE CLAIM FORM — CMS-1500", fill="black", font=font_title)
    draw.text((30, 45), "APPROVED BY NATIONAL UNIFORM CLAIM COMMITTEE (NUCC) 02/12", fill="black", font=font_small)

    # Draw a simple grid/boxes
    y_start = 70
    box_h = 40
    margin = 30

    # Box data: (label, value)
    boxes = [
        ("1. INSURANCE TYPE", "Medicare"),
        ("1a. INSURED'S I.D. NUMBER", "123-45-6789-A"),
        ("2. PATIENT'S NAME (Last, First, MI)", "DOE, JOHN Q"),
        ("3. PATIENT'S DATE OF BIRTH", "01/15/1965"),
        ("4. INSURED'S NAME", "DOE, JOHN Q"),
        ("5. PATIENT'S ADDRESS", "123 MAIN ST, ANYTOWN, CA 90210"),
        ("6. PATIENT RELATIONSHIP TO INSURED", "Self"),
        ("7. INSURED'S ADDRESS", "123 MAIN ST, ANYTOWN, CA 90210"),
        ("9. OTHER INSURED'S NAME", ""),
        ("11. INSURED'S POLICY/GROUP #", "GRP-98765"),
        ("12. PATIENT'S SIGNATURE", "Signed"),
        ("14. DATE OF CURRENT ILLNESS", "03/01/2025"),
        ("17. REFERRING PROVIDER NAME", "SMITH, ROBERT MD"),
        ("21. DIAGNOSIS CODES (ICD-10)", "A. E11.9  B. I10  C. E78.5  D. Z00.00"),
        ("23. PRIOR AUTHORIZATION #", "PA-2025-00123"),
        ("24A. DATE(S) OF SERVICE (From-To)", "03/15/2025 - 03/15/2025"),
        ("24B. PLACE OF SERVICE", "11"),
        ("24D. CPT/HCPCS CODE", "99213"),
        ("24E. DIAGNOSIS POINTER", "A,B"),
        ("24F. CHARGES", "$150.00"),
        ("24G. DAYS/UNITS", "1"),
        ("24J. RENDERING PROVIDER NPI", "1234567890"),
        ("25. FEDERAL TAX ID", "12-3456789"),
        ("28. TOTAL CHARGE", "$150.00"),
        ("29. AMOUNT PAID", "$0.00"),
        ("30. BALANCE DUE", "$150.00"),
        ("31. PHYSICIAN SIGNATURE", "Signed: JANE WILLIAMS MD"),
        ("32. SERVICE FACILITY", "MAIN STREET MEDICAL GROUP"),
        ("33. BILLING PROVIDER", "MAIN STREET MEDICAL GROUP — NPI: 1234567890"),
    ]

    for i, (label, value) in enumerate(boxes):
        y = y_start + i * box_h
        # Label
        draw.text((margin, y), label, fill="black", font=font_small)
        # Value
        if value:
            draw.text((margin + 10, y + 18), value, fill="blue", font=font)

    # Save
    img.save(output_path)
    print(f"Sample CMS-1500 form saved to: {output_path}")


def create_sample_ub04(output_path: str = "sample_ub04.png") -> None:
    """Generate a realistic-looking UB-04 claim form."""
    width, height = 1200, 1600
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)

    try:
        font_title = ImageFont.truetype("Arial", 16)
        font = ImageFont.truetype("Arial", 14)
        font_small = ImageFont.truetype("Arial", 11)
    except OSError:
        font_title = ImageFont.load_default()
        font = ImageFont.load_default()
        font_small = ImageFont.load_default()

    draw.text((30, 20), "UB-04 CMS-1450 — INSTITUTIONAL CLAIM FORM", fill="black", font=font_title)

    y_start = 60
    box_h = 35
    margin = 30

    boxes = [
        ("1. PROVIDER NAME/ADDRESS", "GENERAL HOSPITAL — 456 MEDICAL DR, ANYTOWN, CA 90210"),
        ("2. PAY-TO NAME/ADDRESS", "GENERAL HOSPITAL BILLING DEPT — SAME"),
        ("3a. PATIENT CONTROL #", "PT-2025-00456"),
        ("3b. MEDICAL RECORD #", "MR-987654"),
        ("4. TYPE OF BILL", "111"),
        ("5. FEDERAL TAX #", "98-7654321"),
        ("6. STATEMENT COVERS PERIOD", "03/10/2025 - 03/14/2025"),
        ("8. PATIENT NAME", "DOE, JANE M"),
        ("9. PATIENT ADDRESS", "789 OAK AVE, ANYTOWN, CA 90211"),
        ("10. PATIENT BIRTHDATE", "07/22/1978"),
        ("11. PATIENT SEX", "F"),
        ("12. ADMISSION DATE", "03/10/2025"),
        ("14. ADMISSION TYPE", "3 - Elective"),
        ("17. PATIENT STATUS", "01 - Discharged to home"),
        ("42. REVENUE CODE", "0300 - Laboratory"),
        ("43. REVENUE DESCRIPTION", "Clinical Lab Services"),
        ("44. HCPCS/RATE", "80053"),
        ("45. SERVICE DATE", "03/10/2025"),
        ("46. SERVICE UNITS", "1"),
        ("47. TOTAL CHARGES", "$850.00"),
        ("50. PAYER ID", "MCR-12345"),
        ("56. NPI", "0987654321"),
        ("58. INSURED NAME", "DOE, JANE M"),
        ("60. INSURED UNIQUE ID", "987-65-4321-B"),
        ("66. DIAGNOSIS VERSION", "ICD-10-CM"),
        ("67. PRINCIPAL DIAGNOSIS", "J18.9 - Pneumonia, unspecified"),
        ("68-75. OTHER DIAGNOSIS", "E11.9, I10, E78.5"),
        ("76. ATTENDING NPI", "0987654321"),
        ("80. REMARKS", "Prior auth: PA-2025-00456"),
    ]

    for i, (label, value) in enumerate(boxes):
        y = y_start + i * box_h
        draw.text((margin, y), label, fill="black", font=font_small)
        if value:
            draw.text((margin + 12, y + 16), value, fill="blue", font=font)

    img.save(output_path)
    print(f"Sample UB-04 form saved to: {output_path}")


if __name__ == "__main__":
    create_sample_cms1500("sample_cms1500.png")
    create_sample_ub04("sample_ub04.png")
    print("Done! Use these sample forms to test the upload pipeline.")
