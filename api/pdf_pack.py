"""Render bilingual English + Hindi Complaint Pack PDF using fpdf2 + uharfbuzz."""
import os
from pathlib import Path
from fpdf import FPDF

FONTS_DIR = Path(__file__).resolve().parent / "fonts"


def build_complaint_pdf(payload: dict, scan_item: dict | None = None) -> bytes:
    """Create a printable cybercrime/bank complaint pack PDF without persisting caller PII."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    noto_en = FONTS_DIR / "NotoSans-Regular.ttf"
    noto_hi = FONTS_DIR / "NotoSansDevanagari-Regular.ttf"
    if noto_en.exists() and noto_hi.exists():
        pdf.add_font("Noto", "", str(noto_en))
        pdf.add_font("Deva", "", str(noto_hi))
        pdf.set_font("Noto", "", 11)
        pdf.set_fallback_fonts(["Deva"])
        pdf.set_text_shaping(use_shaping_engine=True)
    else:
        pdf.set_font("Helvetica", "", 11)

    def line(txt: str, size: int = 11, gap: int = 7):
        pdf.set_x(pdf.l_margin)
        pdf.set_font_size(size)
        pdf.multi_cell(pdf.epw, gap, str(txt), new_x="LMARGIN", new_y="NEXT", wrapmode="CHAR")

    line("SHAGUN CHECK — CYBERCRIME & BANK COMPLAINT PACK / साइबर क्राइम और बैंक शिकायत पत्र", 14, 8)
    pdf.ln(2)
    line("Helpline / हेल्पलाइन: 1930  |  Portal / पोर्टल: https://cybercrime.gov.in", 11, 7)
    pdf.ln(2)

    fields = [
        ("Complainant / शिकायतकर्ता", payload.get("complainant_name") or "-"),
        ("Bank / बैंक", payload.get("bank_name") or "-"),
        ("Transaction UTR / ट्रांज़ैक्शन नंबर", payload.get("utr") or "-"),
        ("Amount (INR) / राशि (रुपये)", payload.get("amount") or "-"),
        ("Date / तारीख", payload.get("incident_date") or "-"),
        ("Suspicious App/Message / संदिग्ध ऐप या संदेश", payload.get("app_name") or "-"),
        ("Notes / विवरण", payload.get("notes") or "-"),
    ]
    for label, val in fields:
        line(f"{label}: {val}", 11, 7)

    if scan_item and isinstance(scan_item.get("result"), dict):
        pdf.ln(3)
        res = scan_item["result"]
        line("Technical Summary / तकनीकी जाँच सारांश:", 12, 8)
        line(f"Verdict / परिणाम: {res.get('verdict', 'unknown')}  |  SHA-256: {scan_item.get('sha256', '-')}", 10, 6)
        rules = ", ".join(res.get("rules", [])) or "none"
        line(f"Indicators / संकेत: {rules}", 10, 6)

    pdf.ln(3)
    line(
        "Action Requested / आवश्यक कार्रवाई: Please freeze disputed transaction/UTR under I4C 1930 golden-hour "
        "protocol and preserve logs. / कृपया I4C 1930 नियम के तहत संबंधित ट्रांज़ैक्शन को तुरंत होल्ड करें।",
        10,
        6,
    )
    return bytes(pdf.output())
