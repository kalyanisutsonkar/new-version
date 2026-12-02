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
SAFE_BG = colors.HexColor("#E8F5EC")
SAFE_FG = colors.HexColor("#166534")
WARN_BG = colors.HexColor("#FFF4DF")
WARN_FG = colors.HexColor("#92400E")
RISK_BG = colors.HexColor("#FDE8E7")
RISK_FG = colors.HexColor("#B42318")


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
        "status_safe": ParagraphStyle(
            "CrispExportStatusSafe", parent=base["BodyText"], fontName="Helvetica-Bold",
            fontSize=7.5, leading=9.5, textColor=SAFE_FG,
        ),
        "status_warn": ParagraphStyle(
            "CrispExportStatusWarn", parent=base["BodyText"], fontName="Helvetica-Bold",
            fontSize=7.5, leading=9.5, textColor=WARN_FG,
        ),
        "status_risk": ParagraphStyle(
            "CrispExportStatusRisk", parent=base["BodyText"], fontName="Helvetica-Bold",
            fontSize=7.5, leading=9.5, textColor=RISK_FG,
        ),
    }


def _paragraph(value, style):
    return Paragraph(escape(str(value)), style)


def _table(rows, widths, styles, header=True, status_columns=None):
    status_columns = status_columns or {}
    formatted = []
    for row_index, row in enumerate(rows):
        formatted_row = []
        for col_index, cell in enumerate(row):
            status = status_columns.get((row_index, col_index))
            p_style = (
                styles[f"status_{status}"] if status
                else styles["cell_header"] if header and row_index == 0
                else styles["cell"]
            )
            formatted_row.append(_paragraph(cell, p_style))
        formatted.append(formatted_row)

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
    status_colors = {"safe": SAFE_BG, "warn": WARN_BG, "risk": RISK_BG}
    for (row_index, col_index), status in status_columns.items():
        table.setStyle(TableStyle([
            ("BACKGROUND", (col_index, row_index), (col_index, row_index), status_colors[status]),
            ("BOX", (col_index, row_index), (col_index, row_index), 0.5, colors.white),
        ]))
    return table


def _hq_status(value):
    return ("Above benchmark", "risk") if float(value) > 1 else ("At/below benchmark", "safe")


def _cr_status(value):
    value = float(value)
    if value > 1e-4:
        return "Above common range", "risk"
    if value >= 1e-6:
        return "Within common range", "warn"
    return "Below common range", "safe"


def _add_input_details(story, details, styles, heading="Assessment inputs supplied"):
    if not details:
        return
    rows = [["Input", "Value supplied"]]
    for label, value in details.items():
        if value in (None, "", [], {}):
            continue
        rows.append([str(label), str(value)])
    if len(rows) > 1:
        story.append(Paragraph(heading, styles["heading"]))
        story.append(_table(rows, [2.3 * inch, 4.9 * inch], styles))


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


def generate_module1_pdf_report(results, site_id, assessment_mode, pathways, assessment_details=None):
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
            ["Metric", "Result", "Screening interpretation"],
            ["Median combined HI (P50)", f"{float(hi.get('p50', 0.0)):.3g}", _hq_status(hi.get("p50", 0.0))[0]],
            ["95th percentile combined HI (P95)", f"{float(hi.get('p95', 0.0)):.3g}", _hq_status(hi.get("p95", 0.0))[0]],
            ["Population exceeding HI > 1", f"{float(hi.get('exc', 0.0)):.1f}%", "Share above non-cancer benchmark"],
            ["95th percentile combined CR (P95)", f"{float(cr.get('p95', 0.0)):.3e}", _cr_status(cr.get("p95", 0.0))[0]],
            ["Population exceeding CR > 1e-5", f"{float(cr.get('exc_cpcb', 0.0)):.1f}%", "Share above selected comparison level"],
            ["S-Toxicity score", f"{tox.get('s_toxicity', 0)} / 5 - {tox.get('overall_level', 'Not available')}", "Priority scoring input"],
        ], [2.85 * inch, 1.3 * inch, 3.05 * inch], styles, status_columns={
            (1, 2): _hq_status(hi.get("p50", 0.0))[1],
            (2, 2): _hq_status(hi.get("p95", 0.0))[1],
            (4, 2): _cr_status(cr.get("p95", 0.0))[1],
        }))

        per_chem = results.get("per_chem", [])
        if per_chem:
            story.append(Paragraph("Contaminant results", styles["heading"]))
            rows = [["Contaminant", "Medium", "P50 HQ", "P95 HQ", "P95 CR", "HQ exceedance", "Status"]]
            status_columns = {}
            for row_index, item in enumerate(per_chem, start=1):
                _, hq_color = _hq_status(item.get("p95_hq", 0.0))
                _, cr_color = _cr_status(item.get("p95_cr", 0.0))
                combined_color = "risk" if "risk" in (hq_color, cr_color) else "warn" if "warn" in (hq_color, cr_color) else "safe"
                status_columns[(row_index, 6)] = combined_color
            rows.extend([
                [
                    item.get("chem_name", "Contaminant"),
                    " — ".join(part for part in (item.get("medium", ""), item.get("calculation_status", "")) if part),
                    f"{float(item.get('p50_hq', 0.0)):.3g}",
                    f"{float(item.get('p95_hq', 0.0)):.3g}",
                    f"{float(item.get('p95_cr', 0.0)):.3e}",
                    f"{float(item.get('exc_hq', 0.0)):.1f}%",
                    "Review" if _hq_status(item.get("p95_hq", 0.0))[1] == "risk" or _cr_status(item.get("p95_cr", 0.0))[1] == "risk" else "Monitor" if _hq_status(item.get("p95_hq", 0.0))[1] == "warn" or _cr_status(item.get("p95_cr", 0.0))[1] == "warn" else "At/below",
                ]
                for item in per_chem
            ])
            story.append(_table(rows, [1.35 * inch, 0.65 * inch, 0.62 * inch, 0.62 * inch, 0.9 * inch, 0.85 * inch, 1.36 * inch], styles, status_columns=status_columns))
    else:
        details = results.get("details", [])
        max_hq = max((float(item.get("hq", 0.0)) for item in details), default=0.0)
        combined_cr = float(results.get("combined_cr", 0.0))
        story.append(Paragraph("Quantitative risk summary", styles["heading"]))
        hi_value = float(results.get("combined_hi", 0.0))
        story.append(_table([
            ["Metric", "Result", "Screening interpretation"],
            ["Maximum Hazard Quotient (HQ)", f"{max_hq:.3g}", _hq_status(max_hq)[0]],
            ["Combined Hazard Index (HI)", f"{hi_value:.3g}", _hq_status(hi_value)[0]],
            ["Combined Carcinogenic Risk (CR)", f"{combined_cr:.3e}", _cr_status(combined_cr)[0]],
            ["Dominant risk medium", results.get("dominant_medium", "Not specified"), ""],
        ], [2.65 * inch, 1.25 * inch, 3.3 * inch], styles, status_columns={
            (1, 2): _hq_status(max_hq)[1],
            (2, 2): _hq_status(hi_value)[1],
            (3, 2): _cr_status(combined_cr)[1],
        }))
        if details:
            story.append(Paragraph("Contaminant results", styles["heading"]))
            rows = [["Contaminant", "Medium", "Concentration", "HQ", "CR", "Status"]]
            rows.extend([
                [
                    item.get("chem", "Contaminant"),
                    " — ".join(part for part in (item.get("medium", ""), item.get("calculation_status", "")) if part),
                    "Not provided" if item.get("conc") is None else f"{float(item.get('conc', 0.0)):.4g}",
                    f"{float(item.get('hq', 0.0)):.3g}",
                    f"{float(item.get('cr', 0.0)):.3e}",
                    "Review" if _hq_status(item.get("hq", 0.0))[1] == "risk" or _cr_status(item.get("cr", 0.0))[1] == "risk" else "Monitor" if _hq_status(item.get("hq", 0.0))[1] == "warn" or _cr_status(item.get("cr", 0.0))[1] == "warn" else "At/below",
                ]
                for item in details
            ])
            status_columns = {}
            for row_index, item in enumerate(details, start=1):
                hq_color = _hq_status(item.get("hq", 0.0))[1]
                cr_color = _cr_status(item.get("cr", 0.0))[1]
                status_columns[(row_index, 5)] = "risk" if "risk" in (hq_color, cr_color) else "warn" if "warn" in (hq_color, cr_color) else "safe"
            story.append(_table(rows, [1.45 * inch, 0.62 * inch, 1.0 * inch, 0.65 * inch, 1.0 * inch, 1.93 * inch], styles, status_columns=status_columns))

    _add_input_details(story, assessment_details, styles)

    story.extend([
        Spacer(1, 12),
        Paragraph(
            "Color key: green indicates at/below the screening benchmark; amber indicates the commonly used carcinogenic risk-management band; red indicates above the screening benchmark/range. These labels are screening interpretations and do not certify a site or person as safe or unsafe.",
            styles["body"],
        ),
        Spacer(1, 6),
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
        Paragraph("Module 2 (Site Prioritization for Remediation)", styles["title"]),
        Paragraph(
            f"CRISP V1.0 | Comparative site prioritization scores | Generated {datetime.now().strftime('%d %B %Y')}",
            styles["subtitle"],
        ),
        Spacer(1, 10),
    ]

    rows = [["Priority", "Site", "Site Prioritization Score (SPS)", "Δtie*", "TBPS*"]]
    rank_statuses = {}
    for item in ranked_sites:
        site_label = str(item.get("name", "Site"))
        if item.get("tie_break_applied"):
            site_label += " (tie-break applied)"
        rows.append([
            str(item.get("rank", "-")),
            site_label,
            f"{float(item.get('sps_multiplicative', 0.0)):.2f}",
            f"{float(item.get('delta_tie')):.4f}" if item.get("tie_break_applied") else "-",
            f"{float(item.get('tbps')):.4f}" if item.get("tie_break_applied") and item.get("tbps") is not None else "-",
        ])
        rank_statuses[(len(rows) - 1, 0)] = "risk" if int(item.get("rank", 999)) == 1 else "warn" if int(item.get("rank", 999)) <= 3 else "safe"
    story.append(_table(rows, [0.72 * inch, 2.2 * inch, 1.55 * inch, 1.1 * inch, 1.35 * inch], styles, status_columns=rank_statuses))
    story.append(Spacer(1, 4))
    story.append(Paragraph("* Δtie and TBPS are calculated and shown only for sites tied on SPS. Non-tied sites are ordered by SPS.", styles["body"]))
    story.append(Paragraph("Priority 1 is the highest comparative remediation priority. Red, amber, and green indicate rank order only; they are not a safety classification.", styles["body"]))
    story.append(Paragraph("Site assessment details", styles["heading"]))
    for item in ranked_sites:
        site_name = str(item.get("name", "Site"))
        hi_value = float(item.get("hi", 0.0))
        cr_value = float(item.get("cr", 0.0))
        hq_label, hq_color = _hq_status(hi_value)
        cr_label, cr_color = _cr_status(cr_value)
        detail_rows = [
            ["Input / result", "Value", "Screening interpretation"],
            ["S-Toxicity", f"{float(item.get('s_tox', 0.0)):.2f} / 5", "Risk score input"],
            ["S-Population", f"{float(item.get('s_pop', 0.0)):.2f} / 5", f"Effective population: {float(item.get('p_eff', 0.0)):,.0f}"],
            ["S-Pathway", f"{float(item.get('s_pathway', 0.0)):.2f} / 5", "Risk score input"],
            ["S-Vulnerability", f"{float(item.get('s_vuln', 0.0)):.2f} / 5", "Risk score input"],
            ["Selected contaminated media", item.get("matrices", "Not recorded"), item.get("pathways", "")],
            ["Population values entered", item.get("population_inputs", "Not recorded"), "Distance rings or density"],
            ["Migration criteria entered", item.get("pathway_inputs", "Not recorded"), "Selected criteria for active pathways"],
            ["Vulnerability criteria entered", item.get("vulnerability_inputs", "Not recorded"), "Demographics, water reliance, land use"],
            ["Combined HI", f"{hi_value:.3g}", hq_label],
            ["Combined CR", f"{cr_value:.3e}", cr_label],
            ["SPS", f"{float(item.get('sps_multiplicative', 0.0)):.2f} / 25", f"Priority {item.get('rank', '-') }"],
        ]
        story.append(Paragraph(site_name, styles["heading"]))
        story.append(_table(detail_rows, [2.05 * inch, 1.55 * inch, 3.6 * inch], styles, status_columns={
            (9, 2): hq_color,
            (10, 2): cr_color,
            (11, 2): "risk" if int(item.get("rank", 999)) == 1 else "warn" if int(item.get("rank", 999)) <= 3 else "safe",
        }))
    doc.build(story, onFirstPage=_page_chrome, onLaterPages=_page_chrome)
    return output.getvalue()
