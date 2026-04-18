"""
reports/report_generator.py
────────────────────────────────────────────────────────────────────────────────
Generates the monthly executive PDF report assembling charts and narrative.
"""

import os
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def generate_pdf_report(period: str, chart_paths: dict, kpi_data: dict, output_path: str):
    """
    Generate an executive monthly PDF report using ReportLab.
    chart_paths is a dict mapping chart names to their saved image paths.
    kpi_data is a dictionary of top-level metrics.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    doc = SimpleDocTemplate(output_path, pagesize=letter,
                            rightMargin=40, leftMargin=40,
                            topMargin=40, bottomMargin=40)
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'MainTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=20,
        textColor=colors.HexColor('#0F172A'),
        fontName='Helvetica-Bold'
    )
    h2_style = ParagraphStyle(
        'SubHeading',
        parent=styles['Heading2'],
        fontSize=16,
        spaceAfter=15,
        spaceBefore=15,
        textColor=colors.HexColor('#334155'),
        fontName='Helvetica-Bold'
    )
    normal_style = styles['Normal']
    normal_style.fontSize = 11
    normal_style.textColor = colors.HexColor('#475569')
    normal_style.leading = 14
    
    elements = []
    
    # ── Title Page / Header ────────────────────────
    elements.append(Paragraph(f"Monthly Performance & Competitive Intelligence Report", title_style))
    elements.append(Paragraph(f"Reporting Period: <b>{period}</b> | Generated: {datetime.now().strftime('%Y-%m-%d')}", normal_style))
    elements.append(Spacer(1, 20))
    
    # ── Executive Narrative ────────────────────────
    narrative = f"""
    This report summarizes the operational and competitive performance for {period}. 
    Total revenue trend remains stable with a MoM growth of {kpi_data.get('mom_growth', 'N/A')}%. 
    Gross margins are averaged at {kpi_data.get('gross_margin', 'N/A')}%. Market positioning indicates 
    we maintain a share of approximately {kpi_data.get('market_share', 'N/A')}%.
    """
    elements.append(Paragraph(narrative, normal_style))
    elements.append(Spacer(1, 20))
    
    # ── KPI Summary Table ─────────────────────────
    data = [
        ['Metric', 'Value', 'Status'],
        ['Total Revenue ($M)', f"${float(kpi_data.get('total_revenue', 0))/1000000:.2f}M", 'Target Achieved'],
        ['Gross Margin', f"{kpi_data.get('gross_margin', 0)}%", 'Stable'],
        ['YoY Growth', f"{kpi_data.get('yoy_growth', 0)}%", 'Positive'],
        ['Market Share', f"{kpi_data.get('market_share', 0)}%", 'Tracking']
    ]
    t = Table(data, colWidths=[150, 150, 150])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0EA5E9')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 12),
        ('BOTTOMPADDING', (0,0), (-1,0), 12),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#F8FAFC')),
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor('#E2E8F0')),
        ('FONTSIZE', (0,1), (-1,-1), 10),
        ('TEXTCOLOR', (0,1), (-1,-1), colors.HexColor('#334155')),
        ('BOTTOMPADDING', (0,1), (-1,-1), 8),
        ('TOPPADDING', (0,1), (-1,-1), 8),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 30))
    
    # Helper to add chart if exists
    def add_chart(header, chart_key, width=500, height=250):
        if chart_key in chart_paths and os.path.exists(chart_paths[chart_key]):
            elements.append(Paragraph(header, h2_style))
            img = Image(chart_paths[chart_key], width=width, height=height)
            elements.append(img)
            elements.append(Spacer(1, 10))

    # ── Section 1: Financial Performance ──────────
    add_chart("Revenue Trend & Forecast", "revenue_trend")
    add_chart("Year-over-Year Growth", "yoy_growth")
    elements.append(PageBreak())
    
    # ── Section 2: Regional & Product Mix ─────────
    add_chart("Regional Revenue Performance", "regional_share")
    add_chart("Product Revenue Mix", "product_mix", width=350, height=350)
    add_chart("Product Performance Matrix", "product_matrix")
    elements.append(PageBreak())
    
    # ── Section 3: Competitive Intelligence ───────
    add_chart("Market Share Trend", "market_share")
    add_chart("Competitor Benchmarks", "competitor_radar", width=400, height=400)
    elements.append(PageBreak())
    
    # ── Section 4: Market Opportunity ─────────────
    add_chart("TAM/SAM/SOM Market Sizing", "tam_sam_som")
    add_chart("Market Addressable Growth", "market_growth")
    
    # Build PDF
    doc.build(elements)
    print(f"  [+] PDF Report generated: {output_path}")

