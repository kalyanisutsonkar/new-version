from datetime import datetime
from html import escape
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


GREEN = colors.HexColor("#064E3B")
BLUE = colors.HexColor("#1E3A8A")
INK = colors.HexColor("#172B3A")
MUTED = colors.HexColor("#64748B")
GRID = colors.HexColor("#DCE5E1")
PALE = colors.HexColor("#F3F8F5")


def _styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "CrispExportTitle", parent=base["Title"], fontName="Helvetica-Bold",
            fontSize=19, leading=23, textColor=GREEN, alignment=0, spaceAfter=4,
        ),
        "subtitle": ParagraphStyle(
            "CrispExportSubtitle", parent=base["Normal"], fontSize=8.5,
            leading=12, textColor=MUTED, spaceAfter=12,
        ),
        "heading": ParagraphStyle(
            "CrispExportHeading", parent=base["Heading2"], fontName="Helvetica-Bold",
            fontSize=11, leading=14, textColor=GREEN, spaceBefore=10, spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "CrispExportBody", parent=base["BodyText"], fontSize=8.5,
            leading=12, textColor=INK,
        ),
        "cell": ParagraphStyle(
            "CrispExportCell", parent=base["BodyText"], fontSize=8,
            leading=10.5, textColor=INK,
        ),
        "cell_header": ParagraphStyle(
            "CrispExportCellHeader", parent=base["BodyText"], fontName="Helvetica-Bold",
            fontSize=8, leading=10, textColor=GREEN,
        ),
    }


def _paragraph(value, style):
    return Paragraph(escape(str(value)), style)


def _table(rows, widths, styles, header=True):
    formatted = []
    for row_index, row in enumerate(rows):
        p_style = styles["cell_header"] if header and row_index == 0 else styles["cell"]
        formatted.append([_paragraph(cell, p_style) for cell in row])

    table = Table(formatted, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PALE if header else colors.white),
        ("GRID", (0, 0), (-1, -1), 0.45, GRID),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, colors.HexColor("#FAFCFB")]),
    ]))
    return table


def _page_chrome(canvas, document):
    canvas.saveState()
    page_width, page_height = letter
    canvas.setStrokeColor(GREEN)
    canvas.setLineWidth(2)
    canvas.line(document.leftMargin, page_height - 0.42 * inch, page_width - document.rightMargin, page_height - 0.42 * inch)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(document.leftMargin, 0.35 * inch, "CRISP V1.0 - Decision-support estimates based on supplied site data")
    canvas.drawRightString(page_width - document.rightMargin, 0.35 * inch, f"Page {document.page}")
    canvas.restoreState()


def generate_module1_pdf_report(results, site_id, assessment_mode, pathways):
    """Create a downloadable Module I risk summary for deterministic or stochastic results."""
    output = BytesIO()
    doc = SimpleDocTemplate(
        output, pagesize=letter, rightMargin=36, leftMargin=36,
        topMargin=48, bottomMargin=48, title="CRISP Module I Risk Assessment",
    )
    styles = _styles()
    story = [
        Paragraph("Human Health Risk Assessment", styles["title"]),
        Paragraph(
            f"CRISP V1.0 | Module I: Quantitative Risk Assessment | Generated {datetime.now().strftime('%d %B %Y')}",
            styles["subtitle"],
        ),
        _table([
            ["Site", "Assessment method", "Active exposure pathways"],
            [site_id or "CRISP-SITE-001", assessment_mode, ", ".join(pathways) if pathways else "Not specified"],
        ], [1.35 * inch, 1.55 * inch, 4.3 * inch], styles, header=False),
        Spacer(1, 10),
    ]

    if assessment_mode == "Stochastic":
        hi = results.get("combined_hi", {})
        cr = results.get("combined_cr", {})
        tox = results.get("combined_s_toxicity", {})
        story.append(Paragraph("Population risk summary", styles["heading"]))
        story.append(_table([
            ["Metric", "Result"],
            ["Median combined HI (P50)", f"{float(hi.get('p50', 0.0)):.3g}"],
            ["95th percentile combined HI (P95)", f"{float(hi.get('p95', 0.0)):.3g}"],
            ["Population exceeding HI > 1", f"{float(hi.get('exc', 0.0)):.1f}%"],
            ["95th percentile combined CR (P95)", f"{float(cr.get('p95', 0.0)):.3e}"],
            ["Population exceeding CR > 1e-5", f"{float(cr.get('exc_cpcb', 0.0)):.1f}%"],
            ["S-Toxicity score", f"{tox.get('s_toxicity', 0)} / 5 - {tox.get('overall_level', 'Not available')}"],
        ], [3.8 * inch, 3.4 * inch], styles))

        per_chem = results.get("per_chem", [])
        if per_chem:
            story.append(Paragraph("Contaminant results", styles["heading"]))
            rows = [["Contaminant", "P50 HQ", "P95 HQ", "P95 CR", "HQ exceedance"]]
            rows.extend([
                [
                    item.get("chem_name", "Contaminant"),
                    f"{float(item.get('p50_hq', 0.0)):.3g}",
                    f"{float(item.get('p95_hq', 0.0)):.3g}",
                    f"{float(item.get('p95_cr', 0.0)):.3e}",
                    f"{float(item.get('exc_hq', 0.0)):.1f}%",
                ]
                for item in per_chem
            ])
            story.append(_table(rows, [2.1 * inch, 0.95 * inch, 0.95 * inch, 1.35 * inch, 1.85 * inch], styles))
    else:
        details = results.get("details", [])
        max_hq = max((float(item.get("hq", 0.0)) for item in details), default=0.0)
        max_cr = float(results.get("max_cr", results.get("combined_cr", 0.0)))
        story.append(Paragraph("Quantitative risk summary", styles["heading"]))
        story.append(_table([
            ["Metric", "Result"],
            ["Maximum Hazard Quotient (HQ)", f"{max_hq:.3g}"],
            ["Combined Hazard Index (HI)", f"{float(results.get('combined_hi', 0.0)):.3g}"],
            ["Maximum Carcinogenic Risk (CR)", f"{max_cr:.3e}"],
            ["Dominant risk medium", results.get("dominant_medium", "Not specified")],
        ], [3.8 * inch, 3.4 * inch], styles))
        if details:
            story.append(Paragraph("Contaminant results", styles["heading"]))
            rows = [["Contaminant", "Concentration", "HQ", "CR"]]
            rows.extend([
                [
                    item.get("chem", "Contaminant"),
                    f"{float(item.get('conc', 0.0)):.4g}",
                    f"{float(item.get('hq', 0.0)):.3g}",
                    f"{float(item.get('cr', 0.0)):.3e}",
                ]
                for item in details
            ])
            story.append(_table(rows, [2.8 * inch, 1.45 * inch, 1.4 * inch, 1.5 * inch], styles))

    story.extend([
        Spacer(1, 12),
        Paragraph(
            "Interpret results alongside site investigation findings and applicable regulatory guidance. "
            "These estimates depend on the supplied data, selected exposure scenario, and model assumptions.",
            styles["body"],
        ),
    ])
    doc.build(story, onFirstPage=_page_chrome, onLaterPages=_page_chrome)
    return output.getvalue()


def generate_module2_pdf_report(ranked_sites):
    """Create a concise multi-site SPS ranking report."""
    output = BytesIO()
    doc = SimpleDocTemplate(
        output, pagesize=letter, rightMargin=36, leftMargin=36,
        topMargin=48, bottomMargin=48, title="CRISP Module II Site Prioritization",
    )
    styles = _styles()
    story = [
        Paragraph("Module 2 (Site Prioritization)", styles["title"]),
        Paragraph(
            f"CRISP V1.0 | Comparative site prioritization scores | Generated {datetime.now().strftime('%d %B %Y')}",
            styles["subtitle"],
        ),
        Paragraph(
            "Additive SPS = (0.40 x S-toxicity) + (0.25 x S-population) + (0.20 x S-pathway) + (0.15 x S-vulnerability)",
            styles["body"],
        ),
        Spacer(1, 4),
        Paragraph(
            "Multiplicative SPS = S-toxicity x {(0.50 x S-population) + (0.30 x S-pathway) + (0.20 x S-vulnerability)}",
            styles["body"],
        ),
        Paragraph("Priority order is based on multiplicative SPS. For equal multiplicative SPS values only, TBPS = SPS + Δtie is used; Δtie = 0.6 × normalized toxicity + 0.4 × normalized effective population. The tie-break changes rank order only and does not change either SPS.", styles["body"]),
        Paragraph("The score weights and bands are screening assumptions and should be validated against the adopted site-prioritization protocol before regulatory or remediation decisions.", styles["body"]),
        Spacer(1, 10),
    ]

    rows = [["Priority", "Site", "Additive SPS", "Multiplicative SPS", "Δtie*", "TBPS*"]]
    for item in ranked_sites:
        site_label = str(item.get("name", "Site"))
        if item.get("tie_break_applied"):
            site_label += " (tie-break applied)"
        rows.append([
            str(item.get("rank", "-")),
            site_label,
            f"{float(item.get('sps_additive', 0.0)):.2f}",
            f"{float(item.get('sps_multiplicative', 0.0)):.2f}",
            f"{float(item.get('delta_tie')):.4f}" if item.get("tie_break_applied") else "-",
            f"{float(item.get('tbps')):.4f}" if item.get("tie_break_applied") and item.get("tbps") is not None else "-",
        ])
    story.append(_table(rows, [0.62 * inch, 1.8 * inch, 1.05 * inch, 1.35 * inch, 0.85 * inch, 1.35 * inch], styles))
    story.append(Spacer(1, 4))
    story.append(Paragraph("* Δtie and TBPS are calculated and shown only for sites tied on multiplicative SPS. Non-tied sites are ordered by multiplicative SPS.", styles["body"]))
    doc.build(story, onFirstPage=_page_chrome, onLaterPages=_page_chrome)
    return output.getvalue()
