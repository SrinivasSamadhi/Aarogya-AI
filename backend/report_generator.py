"""
AarogyaAI - Health Report PDF Generator
Generates professional PDF health reports using reportlab.
"""

import io
import json
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
)

# ── Brand colours ──────────────────────────────────────────────────────────────
PRIMARY   = colors.HexColor("#2E86AB")   # teal-blue
SECONDARY = colors.HexColor("#A23B72")   # purple
SUCCESS   = colors.HexColor("#27AE60")   # green
DANGER    = colors.HexColor("#E74C3C")   # red
WARNING   = colors.HexColor("#F39C12")   # amber
LIGHT_BG  = colors.HexColor("#F4F6F9")
DARK_TEXT = colors.HexColor("#2C3E50")
MUTED     = colors.HexColor("#7F8C8D")
WHITE     = colors.white

# ── Friendly label maps ────────────────────────────────────────────────────────
DISEASE_LABELS = {
    "diabetes":  "Diabetes",
    "heart":     "Heart Disease",
    "liver":     "Liver Disease",
    "kidney":    "Kidney Disease",
}

FIELD_LABELS = {
    # Diabetes
    "Pregnancies": "Pregnancies",
    "Glucose": "Glucose (mg/dL)",
    "BloodPressure": "Blood Pressure (mmHg)",
    "SkinThickness": "Skin Thickness (mm)",
    "Insulin": "Insulin (μU/mL)",
    "BMI": "BMI (kg/m²)",
    "DiabetesPedigreeFunction": "Diabetes Pedigree Function",
    "Age": "Age (years)",
    # Heart
    "age": "Age (years)",
    "sex": "Sex",
    "cp": "Chest Pain Type",
    "trestbps": "Resting Blood Pressure (mmHg)",
    "chol": "Serum Cholesterol (mg/dL)",
    "fbs": "Fasting Blood Sugar > 120 mg/dL",
    "restecg": "Resting ECG Results",
    "thalach": "Max Heart Rate Achieved",
    "exang": "Exercise Induced Angina",
    "oldpeak": "ST Depression (Oldpeak)",
    "slope": "Slope of Peak ST Segment",
    "ca": "Major Vessels (Fluoroscopy)",
    "thal": "Thalassemia",
    # Liver
    "Total_Bilirubin": "Total Bilirubin (mg/dL)",
    "Direct_Bilirubin": "Direct Bilirubin (mg/dL)",
    "Alkaline_Phosphotase": "Alkaline Phosphatase (IU/L)",
    "Alamine_Aminotransferase": "Alanine Aminotransferase (IU/L)",
    "Aspartate_Aminotransferase": "Aspartate Aminotransferase (IU/L)",
    "Total_Protiens": "Total Proteins (g/dL)",
    "Albumin": "Albumin (g/dL)",
    "Albumin_and_Globulin_Ratio": "Albumin/Globulin Ratio",
    "Gender": "Gender",
    # Kidney
    "sg": "Specific Gravity",
    "al": "Albumin",
    "su": "Sugar",
    "rbc": "Red Blood Cells",
    "pc": "Pus Cells",
    "pcc": "Pus Cell Clumps",
    "ba": "Bacteria",
    "bgr": "Blood Glucose Random (mg/dL)",
    "bu": "Blood Urea (mg/dL)",
    "sc": "Serum Creatinine (mg/dL)",
    "sod": "Sodium (mEq/L)",
    "pot": "Potassium (mEq/L)",
    "hemo": "Hemoglobin (g/dL)",
    "pcv": "Packed Cell Volume (%)",
    "wc": "White Blood Cell Count (cells/μL)",
    "rc": "Red Blood Cell Count (millions/μL)",
    "htn": "Hypertension",
    "dm": "Diabetes Mellitus",
    "cad": "Coronary Artery Disease",
    "appet": "Appetite",
    "pe": "Pedal Edema",
    "ane": "Anemia",
}


def _styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "title", parent=base["Normal"],
            fontSize=22, textColor=WHITE, fontName="Helvetica-Bold",
            alignment=TA_CENTER, spaceAfter=2,
        ),
        "subtitle": ParagraphStyle(
            "subtitle", parent=base["Normal"],
            fontSize=11, textColor=colors.HexColor("#D0E8F2"),
            alignment=TA_CENTER, spaceAfter=0,
        ),
        "section": ParagraphStyle(
            "section", parent=base["Normal"],
            fontSize=12, textColor=PRIMARY, fontName="Helvetica-Bold",
            spaceBefore=10, spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "body", parent=base["Normal"],
            fontSize=10, textColor=DARK_TEXT, leading=14,
        ),
        "small": ParagraphStyle(
            "small", parent=base["Normal"],
            fontSize=8, textColor=MUTED, leading=11,
        ),
        "disclaimer": ParagraphStyle(
            "disclaimer", parent=base["Normal"],
            fontSize=8, textColor=MUTED, leading=12,
            alignment=TA_CENTER, spaceBefore=6,
        ),
        "result_positive": ParagraphStyle(
            "result_positive", parent=base["Normal"],
            fontSize=14, textColor=DANGER, fontName="Helvetica-Bold",
            alignment=TA_CENTER,
        ),
        "result_negative": ParagraphStyle(
            "result_negative", parent=base["Normal"],
            fontSize=14, textColor=SUCCESS, fontName="Helvetica-Bold",
            alignment=TA_CENTER,
        ),
    }


def _header_table(styles):
    """Branded header block."""
    title = Paragraph("AarogyaAI Health Report", styles["title"])
    subtitle = Paragraph(
        f"Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
        styles["subtitle"],
    )
    tbl = Table([[title], [subtitle]], colWidths=[17 * cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PRIMARY),
        ("TOPPADDING",    (0, 0), (-1, -1), 16),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 16),
        ("LEFTPADDING",   (0, 0), (-1, -1), 12),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
        ("ROUNDEDCORNERS", [8]),
    ]))
    return tbl


def _section_header(text, styles):
    return Paragraph(f"▸  {text}", styles["section"])


def _divider():
    return HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#DDE3EA"), spaceAfter=6)


def _patient_table(user, styles):
    dob = user.get("date_of_birth") or user.get("dob") or "—"
    data = [
        ["Full Name",  user.get("full_name", "—"),  "Gender", user.get("gender", "—")],
        ["Email",      user.get("email", "—"),       "Date of Birth", dob],
    ]
    tbl = Table(data, colWidths=[3.5*cm, 5.5*cm, 3.5*cm, 4.5*cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (0, -1), LIGHT_BG),
        ("BACKGROUND",   (2, 0), (2, -1), LIGHT_BG),
        ("FONTNAME",     (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME",     (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE",     (0, 0), (-1, -1), 9),
        ("TEXTCOLOR",    (0, 0), (-1, -1), DARK_TEXT),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [WHITE, colors.HexColor("#FAFBFC")]),
        ("BOX",          (0, 0), (-1, -1), 0.5, colors.HexColor("#DDE3EA")),
        ("INNERGRID",    (0, 0), (-1, -1), 0.3, colors.HexColor("#DDE3EA")),
        ("TOPPADDING",   (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
        ("LEFTPADDING",  (0, 0), (-1, -1), 8),
    ]))
    return tbl


def _result_block(prediction, styles):
    disease = DISEASE_LABELS.get(prediction.get("disease_type", ""), prediction.get("disease_type", "Unknown"))
    result  = prediction.get("prediction_result", "Unknown")
    conf    = prediction.get("confidence")
    date    = prediction.get("prediction_date", "—")

    is_positive = "positive" in str(result).lower()
    result_color = DANGER if is_positive else SUCCESS
    result_label = "⚠ HIGH RISK — Positive" if is_positive else "✔ LOW RISK — Negative"

    summary_data = [
        ["Disease Screened", disease],
        ["Prediction Result", result_label],
        ["Confidence Score", f"{float(conf)*100:.1f}%" if conf is not None else "—"],
        ["Prediction Date",  str(date)[:19] if date else "—"],
    ]
    tbl = Table(summary_data, colWidths=[5*cm, 12*cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (0, -1), LIGHT_BG),
        ("FONTNAME",      (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 10),
        ("TEXTCOLOR",     (0, 0), (0, -1), DARK_TEXT),
        ("TEXTCOLOR",     (1, 1), (1, 1), result_color),
        ("FONTNAME",      (1, 1), (1, 1), "Helvetica-Bold"),
        ("BOX",           (0, 0), (-1, -1), 0.5, colors.HexColor("#DDE3EA")),
        ("INNERGRID",     (0, 0), (-1, -1), 0.3, colors.HexColor("#DDE3EA")),
        ("TOPPADDING",    (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS",(0, 0), (-1, -1), [WHITE, colors.HexColor("#FAFBFC")]),
    ]))
    return tbl


def _input_params_table(prediction, styles):
    raw = prediction.get("input_data", "{}")
    try:
        params = json.loads(raw) if isinstance(raw, str) else raw
    except Exception:
        params = {}

    if not params:
        return Paragraph("No input parameters recorded.", styles["small"])

    rows = [["Parameter", "Value"]]
    for key, val in params.items():
        label = FIELD_LABELS.get(key, key.replace("_", " ").title())
        rows.append([label, str(val)])

    col_w = [9*cm, 8*cm]
    tbl = Table(rows, colWidths=col_w)
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0), PRIMARY),
        ("TEXTCOLOR",     (0, 0), (-1, 0), WHITE),
        ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WHITE, LIGHT_BG]),
        ("BOX",           (0, 0), (-1, -1), 0.5, colors.HexColor("#DDE3EA")),
        ("INNERGRID",     (0, 0), (-1, -1), 0.3, colors.HexColor("#DDE3EA")),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
    ]))
    return tbl


def _appointments_table(appointments, styles):
    if not appointments:
        return Paragraph("No appointments found for this prediction.", styles["small"])

    rows = [["Doctor", "Specialization", "Date", "Time", "Status"]]
    for apt in appointments:
        status = apt.get("status", "—").capitalize()
        rows.append([
            apt.get("doctor_name", "—"),
            apt.get("specialization", "—"),
            str(apt.get("appointment_date", "—")),
            str(apt.get("appointment_time", "—")),
            status,
        ])

    status_colors = {"Approved": SUCCESS, "Rejected": DANGER, "Pending": WARNING}
    tbl = Table(rows, colWidths=[4*cm, 4*cm, 3*cm, 2.5*cm, 3.5*cm])
    style_cmds = [
        ("BACKGROUND",    (0, 0), (-1, 0), SECONDARY),
        ("TEXTCOLOR",     (0, 0), (-1, 0), WHITE),
        ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WHITE, LIGHT_BG]),
        ("BOX",           (0, 0), (-1, -1), 0.5, colors.HexColor("#DDE3EA")),
        ("INNERGRID",     (0, 0), (-1, -1), 0.3, colors.HexColor("#DDE3EA")),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
    ]
    for i, apt in enumerate(appointments, start=1):
        status = apt.get("status", "").capitalize()
        c = status_colors.get(status)
        if c:
            style_cmds.append(("TEXTCOLOR", (4, i), (4, i), c))
            style_cmds.append(("FONTNAME",  (4, i), (4, i), "Helvetica-Bold"))
    tbl.setStyle(TableStyle(style_cmds))
    return tbl


def generate_health_report(user: dict, prediction: dict, appointments: list) -> bytes:
    """
    Generate a PDF health report and return it as bytes.

    Args:
        user:        dict with keys: full_name, email, gender, date_of_birth
        prediction:  dict with keys: disease_type, prediction_result, confidence,
                     input_data (JSON str), prediction_date
        appointments: list of appointment dicts

    Returns:
        PDF content as bytes
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=1.5*cm, bottomMargin=2*cm,
        title="AarogyaAI Health Report",
        author="AarogyaAI",
    )

    styles = _styles()
    story = []

    # ── Header ─────────────────────────────────────────────────────────────────
    story.append(_header_table(styles))
    story.append(Spacer(1, 0.5*cm))

    # ── Patient Information ────────────────────────────────────────────────────
    story.append(_section_header("Patient Information", styles))
    story.append(_divider())
    story.append(_patient_table(user, styles))
    story.append(Spacer(1, 0.4*cm))

    # ── Prediction Summary ─────────────────────────────────────────────────────
    story.append(_section_header("Prediction Summary", styles))
    story.append(_divider())
    story.append(_result_block(prediction, styles))
    story.append(Spacer(1, 0.4*cm))

    # ── Input Parameters ───────────────────────────────────────────────────────
    story.append(_section_header("Submitted Health Parameters", styles))
    story.append(_divider())
    story.append(_input_params_table(prediction, styles))
    story.append(Spacer(1, 0.4*cm))

    # ── Appointments ───────────────────────────────────────────────────────────
    story.append(_section_header("Appointment History", styles))
    story.append(_divider())
    story.append(_appointments_table(appointments, styles))
    story.append(Spacer(1, 0.6*cm))

    # ── Disclaimer ─────────────────────────────────────────────────────────────
    story.append(_divider())
    story.append(Paragraph(
        "⚠ DISCLAIMER: This report is generated by an AI-assisted screening tool and is intended "
        "for informational purposes only. It does not constitute a medical diagnosis. "
        "Please consult a qualified healthcare professional for proper evaluation and treatment.",
        styles["disclaimer"],
    ))
    story.append(Paragraph(
        f"Report ID: AAROGYA-{prediction.get('id', 'N/A')}-{datetime.now().strftime('%Y%m%d')}  |  "
        f"AarogyaAI © {datetime.now().year}",
        styles["disclaimer"],
    ))

    doc.build(story)
    return buffer.getvalue()
