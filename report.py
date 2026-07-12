from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.units import inch
from datetime import datetime
import os
from database import get_all_results

BASE_DIR = "C:\\Users\\panka\\OneDrive\\Desktop\\annunciator"

def generate_report(ai_summary="No AI summary available."):
    filename = os.path.join(BASE_DIR,
        f"GIC_Annunciator_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf")
    doc = SimpleDocTemplate(filename, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()

    # Company Header
    header_style = ParagraphStyle('Header', parent=styles['Title'],
        fontSize=22, textColor=colors.HexColor('#1a1a2e'), spaceAfter=5)
    sub_style = ParagraphStyle('Sub', parent=styles['Normal'],
        fontSize=12, textColor=colors.HexColor('#e94560'), spaceAfter=15)
    info_style = ParagraphStyle('Info', parent=styles['Normal'],
        fontSize=10, spaceAfter=5)

    elements.append(Paragraph("GIC PUNE", header_style))
    elements.append(Paragraph(
        "Digital Assurance — Automated Testing for Next-Gen Annunciator Products",
        sub_style))
    elements.append(Spacer(1, 0.1*inch))

    # Info table
    info_data = [
        ["Report Date", datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
        ["Project",     "Automated Testing for Next-Gen Annunciator Products"],
        ["Company",     "GIC Pune — Industrial Automation Division"],
        ["Test Type",   "AI-Generated Sensor Simulation — 8 Channel Annunciator"],
        ["Standard",   "IEC 61000 Industrial Annunciator Testing Protocol"],
    ]
    info_table = Table(info_data, colWidths=[2*inch, 4.5*inch])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#1a1a2e')),
        ('TEXTCOLOR',  (0,0), (0,-1), colors.white),
        ('FONTNAME',   (0,0), (-1,-1), 'Helvetica'),
        ('FONTSIZE',   (0,0), (-1,-1), 9),
        ('GRID',       (0,0), (-1,-1), 0.5, colors.grey),
        ('PADDING',    (0,0), (-1,-1), 6),
        ('ROWBACKGROUNDS', (0,0), (-1,-1),
         [colors.white, colors.HexColor('#f5f5f5')]),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 0.2*inch))

    # Summary
    results = get_all_results()
    passed  = sum(1 for r in results if r[7] == "PASS")
    failed  = sum(1 for r in results if r[7] == "FAIL")
    total   = len(results)
    rate    = f"{int((passed/total)*100)}%" if total > 0 else "0%"

    elements.append(Paragraph("TEST SUMMARY", styles['Heading2']))
    summary_data = [
        ["Total Channels", "Passed", "Failed", "Pass Rate", "Status"],
        [str(total), str(passed), str(failed), rate,
         "✅ SAFE" if failed == 0 else "⚠️ ATTENTION REQUIRED"]
    ]
    summary_table = Table(summary_data, colWidths=[1.2*inch]*5)
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a1a2e')),
        ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
        ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE',   (0,0), (-1,-1), 10),
        ('ALIGN',      (0,0), (-1,-1), 'CENTER'),
        ('BACKGROUND', (1,1), (1,1), colors.HexColor('#4ecca3')),
        ('BACKGROUND', (2,1), (2,1),
         colors.HexColor('#e94560') if failed > 0 else colors.HexColor('#4ecca3')),
        ('GRID',       (0,0), (-1,-1), 1, colors.grey),
        ('PADDING',    (0,0), (-1,-1), 8),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 0.2*inch))

    # AI Analysis
    elements.append(Paragraph("AI ANALYSIS — GIC ENGINEER REPORT", styles['Heading2']))
    ai_style = ParagraphStyle('AI', parent=styles['Normal'], fontSize=10,
        backColor=colors.HexColor('#f0f8ff'), borderPadding=10, spaceAfter=10)
    elements.append(Paragraph(str(ai_summary), ai_style))
    elements.append(Spacer(1, 0.2*inch))

    # Detailed results
    elements.append(Paragraph("DETAILED 8-CHANNEL TEST RESULTS", styles['Heading2']))
    table_data = [["Ch", "Alarm", "Sensor Reading",
                   "Normal Range", "Expected", "Result", "Timestamp"]]
    for row in results:
        result_text = "PASS" if row[7] == "PASS" else "FAIL"
        table_data.append([
            str(row[1]), row[2], row[3], row[4],
            row[5], result_text, row[8]
        ])

    detail_table = Table(table_data,
        colWidths=[0.3*inch, 1.2*inch, 1.1*inch,
                   1.0*inch, 0.8*inch, 0.6*inch, 1.3*inch])
    detail_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a1a2e')),
        ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
        ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE',   (0,0), (-1,-1), 8),
        ('ALIGN',      (0,0), (-1,-1), 'CENTER'),
        ('GRID',       (0,0), (-1,-1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0,1), (-1,-1),
         [colors.white, colors.HexColor('#f5f5f5')]),
        ('PADDING',    (0,0), (-1,-1), 5),
    ]))
    elements.append(detail_table)
    elements.append(Spacer(1, 0.3*inch))

    # Footer
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'],
        fontSize=8, textColor=colors.grey)
    elements.append(Paragraph(
        "Generated by GIC Pune — Digital Assurance Automated Testing System | "
        "Confidential Industrial Report", footer_style))

    doc.build(elements)
    return filename