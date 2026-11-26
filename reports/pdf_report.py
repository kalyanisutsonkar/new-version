import datetime
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from components.helpers import format_plain_friendly
from data.health_db import get_health_implication_for_chem
from data.remediation_db import get_groundwater_remedy_for_chem

def generate_pdf_report(results, site_id="SITE-001"):
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle('ReportTitle', parent=styles['Heading1'], fontSize=15, textColor=colors.HexColor('#064E3B'), spaceAfter=2)
    sub_title_style = ParagraphStyle('ReportSub', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#64748B'), spaceAfter=10)
    heading_style = ParagraphStyle('SectionHeading', parent=styles['Heading2'], fontSize=10.5, textColor=colors.HexColor('#064E3B'), spaceBefore=8, spaceAfter=4)
    normal_style = ParagraphStyle('ReportNormal', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#172B3A'), spaceAfter=3)

    story = []
    story.append(Paragraph("CRISP Technical Risk Assessment Report", title_style))
    story.append(Paragraph("CRISP — ENVIRONMENTAL & HUMAN HEALTH RISK ASSESSMENT PLATFORM", sub_title_style))
    story.append(Paragraph(f"Site Identification: <b>{site_id}</b> | Assessment Standard: US EPA RAGS Part A & CSIR-NEERI Guidelines", normal_style))
    story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor('#E2E8F0'), spaceAfter=8))

    story.append(Paragraph("1. Executive Risk Metrics (HQ, HI, CR)", heading_style))
    hi_val = results['combined_hi']
    cr_val = results['combined_cr']
    max_hq = max([r['hq'] for r in results['details']]) if results['details'] else 0.0
    max_hq_chem = ""
    for r in results['details']:
        if abs(r['hq'] - max_hq) < 1e-6:
            max_hq_chem = r['chem'].split(" (")[0]
            break

    summary_data = [
        [Paragraph("<b>Evaluation Metric</b>", normal_style), Paragraph("<b>Calculated Value</b>", normal_style), Paragraph("<b>Regulatory Status</b>", normal_style)],
        [Paragraph("Maximum Hazard Quotient (Max HQ)", normal_style), Paragraph(f"<b>{max_hq:.3f}</b> ({max_hq_chem})", normal_style), Paragraph("ELEVATED (≥ 1.0)" if max_hq >= 1.0 else "SAFE (< 1.0)", normal_style)],
        [Paragraph("Combined Hazard Index (HI)", normal_style), Paragraph(f"<b>{hi_val:.3f}</b>", normal_style), Paragraph("ACTION REQUIRED (> 1.0)" if hi_val > 1.0 else "SAFE (≤ 1.0)", normal_style)],
        [Paragraph("Carcinogenic Risk (CR)", normal_style), Paragraph(f"<b>{format_plain_friendly(cr_val)}</b>", normal_style), Paragraph("EXCEEDS SCREENING LEVEL (> 10⁻⁴)" if cr_val > 1e-4 else "ACCEPTABLE RANGE", normal_style)],
        [Paragraph("Dominant Risk Medium", normal_style), Paragraph(str(results['dominant_medium']), normal_style), Paragraph("Primary Exposure Driver", normal_style)]
    ]
    t = Table(summary_data, colWidths=[180, 150, 210])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#F8FAFC')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t)
    story.append(Spacer(1, 8))

    story.append(Paragraph("2. Potential Toxicological Health Implications (US EPA IRIS)", heading_style))
    health_data = [
        [Paragraph("<b>Contaminant & Group</b>", normal_style), Paragraph("<b>Affected Organ(s)</b>", normal_style), Paragraph("<b>Non-Carcinogenic Disease / Effect</b>", normal_style), Paragraph("<b>Environmental Sources</b>", normal_style)]
    ]
    for chem in results.get('evaluated_chems', []):
        entry = get_health_implication_for_chem(chem)
        health_data.append([
            Paragraph(f"<b>{chem}</b><br/><i>{entry.get('group', '')}</i>", normal_style),
            Paragraph(entry.get('organs', '-'), normal_style),
            Paragraph(entry.get('effect', '-'), normal_style),
            Paragraph(entry.get('sources', '-'), normal_style)
        ])
    t_health = Table(health_data, colWidths=[130, 130, 140, 140])
    t_health.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#F8FAFC')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_health)
    story.append(Spacer(1, 8))

    story.append(Paragraph("3. Contaminant-Specific Remediation Technologies (Groundwater & Matrix)", heading_style))
    remedy_table_data = [
        [Paragraph("<b>Contaminant</b>", normal_style), Paragraph("<b>Chemical Group & Subgroup</b>", normal_style), Paragraph("<b>Applicable Remediation Technologies</b>", normal_style)]
    ]
    for chem in results.get('evaluated_chems', []):
        remedy_entry = get_groundwater_remedy_for_chem(chem)
        tech_bullets = "<br/>• " + "<br/>• ".join(remedy_entry['tech'])
        remedy_table_data.append([
            Paragraph(f"<b>{chem}</b>", normal_style),
            Paragraph(f"{remedy_entry['group']}<br/><i>{remedy_entry['subgroup']}</i>", normal_style),
            Paragraph(tech_bullets, normal_style)
        ])
    t_rem = Table(remedy_table_data, colWidths=[130, 150, 260])
    t_rem.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#F8FAFC')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_rem)

    doc.build(story)
    buf.seek(0)
    return buf

