"""PORTIQ — Institutional Quarterly Portfolio Report Generator (PDF)
Designed for European Venture Capital General Partners reporting to Limited Partners.
Includes formal Partner Letter, Macro/Fund Overview, and Audited Portfolio Tables.
"""
import io
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import logic

# Palette: Institutional European Wealth & VC (Obsidian, Sterling Silver, Emerald, Amber, Crimson)
COLOR_INK_DARK = colors.HexColor("#0C111D")
COLOR_INK_MUTED = colors.HexColor("#475467")
COLOR_INK_LIGHT = colors.HexColor("#98A2B3")
COLOR_BORDER = colors.HexColor("#EAECF0")
COLOR_SURFACE_ALT = colors.HexColor("#F8F9FA")
COLOR_HEADER_BG = colors.HexColor("#0C111D")

COLOR_GREEN_SOLID = colors.HexColor("#027A48")
COLOR_GREEN_TINT = colors.HexColor("#ECFDF3")
COLOR_AMBER_SOLID = colors.HexColor("#B54708")
COLOR_AMBER_TINT = colors.HexColor("#FFFAEB")
COLOR_RED_SOLID = colors.HexColor("#B42318")
COLOR_RED_TINT = colors.HexColor("#FEF3F2")

TIER_COLORS = {
    "HEALTHY": (COLOR_GREEN_SOLID, COLOR_GREEN_TINT),
    "NEEDS_MONITORING": (COLOR_AMBER_SOLID, COLOR_AMBER_TINT),
    "CRITICAL": (COLOR_RED_SOLID, COLOR_RED_TINT),
}

WIDTH = landscape(A4)[0] - 28 * mm  # ~269mm printable width

base_styles = getSampleStyleSheet()

STYLE_TITLE = ParagraphStyle(
    "DocTitle",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=18,
    leading=22,
    textColor=COLOR_INK_DARK,
)

STYLE_SUBTITLE = ParagraphStyle(
    "DocSubtitle",
    parent=base_styles["Normal"],
    fontName="Helvetica",
    fontSize=9,
    leading=13,
    textColor=COLOR_INK_MUTED,
)

STYLE_LETTER_GREETING = ParagraphStyle(
    "LetterGreeting",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=10,
    leading=14,
    textColor=COLOR_INK_DARK,
)

STYLE_LETTER_BODY = ParagraphStyle(
    "LetterBody",
    parent=base_styles["Normal"],
    fontName="Helvetica",
    fontSize=8.5,
    leading=12.5,
    textColor=colors.HexColor("#344054"),
)

STYLE_LETTER_SIGN = ParagraphStyle(
    "LetterSign",
    parent=base_styles["Normal"],
    fontName="Helvetica-Oblique",
    fontSize=8.5,
    leading=12.5,
    textColor=COLOR_INK_DARK,
)

STYLE_H2 = ParagraphStyle(
    "SectionH2",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=11,
    leading=15,
    textColor=COLOR_INK_DARK,
)

STYLE_TH = ParagraphStyle(
    "TH",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=7.5,
    leading=9.5,
    textColor=colors.white,
)

STYLE_TD = ParagraphStyle(
    "TD",
    parent=base_styles["Normal"],
    fontName="Helvetica",
    fontSize=7,
    leading=9,
    textColor=COLOR_INK_DARK,
)

STYLE_TD_BOLD = ParagraphStyle(
    "TDBold",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=7,
    leading=9,
    textColor=COLOR_INK_DARK,
)

STYLE_DISCREPANCY = ParagraphStyle(
    "Discrepancy",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=6.5,
    leading=8.5,
    textColor=COLOR_RED_SOLID,
)


def _p(text, style=STYLE_TD):
    return Paragraph(escape(str(text)), style)


def _table(header, rows, widths, row_tints=()):
    """Build an institutional table with dark obsidian header and alternating rows."""
    data = [[Paragraph(escape(c), STYLE_TH) for c in header]]
    for r in rows:
        row_cells = []
        for c in r:
            if isinstance(c, Paragraph):
                row_cells.append(c)
            else:
                row_cells.append(Paragraph(escape(str(c)), STYLE_TD))
        data.append(row_cells)

    style = [
        ("BACKGROUND", (0, 0), (-1, 0), COLOR_HEADER_BG),
        ("GRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]

    for i in range(1, len(data)):
        if i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), COLOR_SURFACE_ALT))

    for i, triage in enumerate(row_tints, start=1):
        if triage in TIER_COLORS:
            solid, tint = TIER_COLORS[triage]
            style.append(("LINEBEFORE", (0, i), (0, i), 3, solid))

    total = sum(widths)
    col_widths = [WIDTH * w / total for w in widths]
    return Table(data, colWidths=col_widths, repeatRows=1, style=TableStyle(style))


def _flags_formatted(result):
    flags = result.get("flags") or []
    if not flags:
        return _p("-", STYLE_TD)
    items = []
    for f in flags:
        code = f.get("code") or ""
        field = f.get("field") or ""
        sev = f.get("severity") or ""
        tag = f"{code} ({field})" if field and code == "MISSING" else code
        if sev in ("CRITICAL", "HIGH"):
            items.append(f"<font color='#B42318'><b>{escape(tag)}</b></font>")
        elif sev == "MEDIUM":
            items.append(f"<font color='#B54708'>{escape(tag)}</font>")
        else:
            items.append(escape(tag))
    return Paragraph(", ".join(items), STYLE_TD)


def _runway_str(result):
    if result.get("net_burn_computed") is not None and result["net_burn_computed"] <= 0:
        return "Self-Sustaining"
    if result.get("runway_computed") is not None:
        return f"{logic.fmt(result['runway_computed'])} mo"
    stated = result["record"].get("runway_stated")
    return "Unknown" if stated is None else f"{logic.fmt(stated)} mo (claimed)"


def build_pdf(records, failed=0, mock=False):
    """Return institutional PDF bytes matching European VC standards."""
    p = logic.aggregate(records)
    now_utc = datetime.now(timezone.utc).strftime("%d %B %Y • %H:%M UTC")

    story = []

    # ==================== PAGE 1: COVER & GP PARTNER LETTER ====================
    # Top Branding Header
    story.append(Paragraph("PORTIQ CAPITAL PARTNERS • EUROPEAN VENTURE FUND II", STYLE_SUBTITLE))
    story.append(Spacer(1, 1 * mm))
    story.append(Paragraph("Quarterly Investment Performance &amp; Fiduciary Report", STYLE_TITLE))
    story.append(Paragraph(f"Reporting Period: Q3 / November 2026 &nbsp;|&nbsp; Generated: {now_utc} &nbsp;|&nbsp; Classification: Strictly Confidential (LP Fiduciary Tier)", STYLE_SUBTITLE))
    story.append(Spacer(1, 3 * mm))
    story.append(HRFlowable(width="100%", thickness=1, color=COLOR_BORDER, spaceBefore=0, spaceAfter=4 * mm))

    # Executive Partner Letter
    letter_text_1 = (
        "Dear Limited Partners,<br/><br/>"
        "We are pleased to present the Q3 2026 Portfolio Performance and Compliance Report for PORTIQ European Fund II. "
        "Against a macroeconomic backdrop of calibrated capital deployment and prolonged enterprise sales cycles across the DACH "
        "and Nordic regions, our portfolio demonstrates resilient capital stewardship and disciplined growth."
    )
    story.append(Paragraph(letter_text_1, STYLE_LETTER_BODY))
    story.append(Spacer(1, 2 * mm))

    total_arr_str = logic.fmt(p["totals"]["arr"]["sum"])
    total_cash_str = logic.fmt(p["totals"]["cash"]["sum"])
    median_rw_str = logic.fmt(p["median_runway"]["value"])
    crit_count = p["triage_counts"].get("CRITICAL", 0)

    letter_text_2 = (
        f"This quarter, aggregate contracted ARR across our {p['count']} monitored portfolio companies expanded to <b>${total_arr_str}</b>, "
        f"supported by <b>${total_cash_str}</b> in total liquid balance sheet reserves. Median verified hard runway currently stands at <b>{median_rw_str} months</b>. "
        f"Through our on-device portfolio intelligence framework, we have maintained continuous audit reconciliation: our algorithms identified "
        f"<b>{crit_count} portfolio asset(s)</b> currently operating with fewer than 6 months of hard cash runway. As a fiduciary priority, our investment team "
        "has proactively engaged with these syndicate leads to explore bridge note extensions and operational cost rationalization well before capital cliffs materialize."
    )
    story.append(Paragraph(letter_text_2, STYLE_LETTER_BODY))
    story.append(Spacer(1, 2 * mm))

    letter_text_3 = (
        "In accordance with our LP Side-Letter commitments and European data protection standards (BaFin / GDPR), all metrics in this report "
        "have been processed locally via encrypted, on-device SLM infrastructure with zero data transmission to external cloud services. "
        "We thank you for your continued partnership and remain at your disposal for questions regarding our portfolio."
    )
    story.append(Paragraph(letter_text_3, STYLE_LETTER_BODY))
    story.append(Spacer(1, 3 * mm))

    sign_text = "Respectfully submitted,<br/><b>The General Partners</b><br/>PORTIQ Capital Partners (Berlin • London • Zürich)"
    story.append(Paragraph(sign_text, STYLE_LETTER_SIGN))
    story.append(Spacer(1, 4 * mm))

    # Portfolio KPI Summary Banner on Page 1
    t, med = p["totals"], p["median_runway"]
    metrics_summary = [
        ("PORTFOLIO ARR", f"${total_arr_str}"),
        ("MONTHLY NET BURN", f"${logic.fmt(t['net_burn']['sum'])}/mo"),
        ("LIQUID CASH RESERVES", f"${total_cash_str}"),
        ("MEDIAN HARD RUNWAY", f"{median_rw_str} months"),
        ("PORTFOLIO HEALTH", f"{p['triage_counts']['HEALTHY']} Healthy / {crit_count} Critical"),
    ]
    summary_data = [
        [Paragraph(f"<b>{m[0]}</b>", STYLE_TD_BOLD) for m in metrics_summary],
        [Paragraph(f"<font size=11 color='#0C111D'><b>{m[1]}</b></font>", STYLE_TD) for m in metrics_summary],
    ]
    summary_table = Table(
        summary_data,
        colWidths=[WIDTH / 5] * 5,
        style=TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), COLOR_SURFACE_ALT),
            ("GRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ])
    )
    story.append(summary_table)

    # Page Break to ensure Tables start on Page 2
    story.append(PageBreak())

    # ==================== PAGE 2: AUDITED PORTFOLIO TABLES ====================
    story.append(Paragraph("TABLE I: AUDITED PORTFOLIO RANKING & CAPITAL HEALTH", STYLE_H2))
    story.append(Paragraph("Reconciled ranking: evaluated on verified hard runway, audited net burn, and metric transparency.", STYLE_SUBTITLE))
    story.append(Spacer(1, 2 * mm))

    ranked = [p["results"][i] for i in p["ranking"]]
    table1_headers = ["#", "Company", "Contracted ARR", "MRR", "Gross Spend", "Net Burn (Audited)", "Cash in Bank", "Hard Runway", "Status", "Audit Flags"]
    table1_rows = []
    table1_tints = []

    for n, a in enumerate(ranked, 1):
        rec = a["record"]
        co_name = rec.get("company") or f"Company {n}"
        triage = a.get("triage", "HEALTHY")
        table1_tints.append(triage)

        arr_val = f"${logic.fmt(rec.get('arr'))}" if rec.get("arr") is not None else "-"
        mrr_val = f"${logic.fmt(rec.get('mrr'))}" if rec.get("mrr") is not None else "-"
        gross_val = f"${logic.fmt(rec.get('gross_burn'))}" if rec.get("gross_burn") is not None else "-"
        net_val = f"${logic.fmt(a.get('net_burn_computed'))}" if a.get("net_burn_computed") is not None else "-"
        cash_val = f"${logic.fmt(rec.get('cash'))}" if rec.get("cash") is not None else "<font color='#B42318'><b>Missing</b></font>"
        rw_str = _runway_str(a)
        status_str = triage.replace("_", " ").title()

        table1_rows.append([
            n,
            Paragraph(f"<b>{escape(co_name)}</b>", STYLE_TD_BOLD),
            arr_val,
            mrr_val,
            gross_val,
            net_val,
            Paragraph(cash_val, STYLE_TD),
            rw_str,
            status_str,
            _flags_formatted(a),
        ])

    story.append(_table(table1_headers, table1_rows, [0.3, 1.8, 1.1, 0.9, 1.0, 1.1, 1.1, 1.1, 1.1, 2.5], table1_tints))
    story.append(Spacer(1, 4 * mm))

    # ==================== TABLE II: SYNDICATE ASKS & CO-INVESTMENT ====================
    asks = [(a["record"].get("company") or f"Company {i+1}", x) for i, a in enumerate(ranked) for x in a["record"].get("asks", [])]
    if asks:
        story.append(KeepTogether([
            Paragraph("TABLE II: SYNDICATE ASKS &amp; CO-INVESTMENT OPPORTUNITIES", STYLE_H2),
            Paragraph("Actionable portfolio requirements: capital bridge syndicates, enterprise commercial introductions, and executive talent.", STYLE_SUBTITLE),
            Spacer(1, 2 * mm),
            _table(["Portfolio Company", "Strategic Request / Co-Investment Requirement"],
                   [[Paragraph(f"<b>{escape(co)}</b>", STYLE_TD_BOLD), Paragraph(escape(req), STYLE_TD)] for co, req in asks],
                   [2.2, 7.8])
        ]))

    # Footer Notice
    story.append(Spacer(1, 4 * mm))
    footer_text = (
        "CONFIDENTIALITY NOTICE: This document contains proprietary portfolio data intended solely for the registered Limited Partners of PORTIQ Capital Fund II. "
        "Unauthorized reproduction or distribution is strictly prohibited under European fiduciary agreements."
    )
    story.append(Paragraph(footer_text, STYLE_SUBTITLE))

    # Compile Document
    out = io.BytesIO()
    doc = SimpleDocTemplate(
        out,
        pagesize=landscape(A4),
        title="PORTIQ Quarterly Investment Performance Report",
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
    )
    doc.build(story)
    return out.getvalue()
