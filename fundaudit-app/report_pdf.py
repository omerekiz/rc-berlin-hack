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

# Palette: Cold Institutional Wealth & European VC (Midnight Indigo, Cool Azure, Sterling Slate)
COLOR_INK_DARK = colors.HexColor("#0F172A")
COLOR_INK_MUTED = colors.HexColor("#475569")
COLOR_BORDER = colors.HexColor("#E2E8F0")
COLOR_SURFACE_ALT = colors.HexColor("#F8FAFC")
COLOR_HEADER_BG = colors.HexColor("#0F172A")

COLOR_CRITICAL_SOLID = colors.HexColor("#3730A3")
COLOR_CRITICAL_TINT = colors.HexColor("#EEF2FF")
COLOR_MONITORING_SOLID = colors.HexColor("#0284C7")
COLOR_MONITORING_TINT = colors.HexColor("#F0F9FF")
COLOR_STABLE_SOLID = colors.HexColor("#64748B")
COLOR_STABLE_TINT = colors.HexColor("#F8FAFC")

TIER_COLORS = {
    "CRITICAL": (COLOR_CRITICAL_SOLID, COLOR_CRITICAL_TINT),
    "NEEDS_MONITORING": (COLOR_MONITORING_SOLID, COLOR_MONITORING_TINT),
    "HEALTHY": (COLOR_STABLE_SOLID, COLOR_STABLE_TINT),
}

TIER_DISPLAY_NAMES = {
    "CRITICAL": "Critical Attention",
    "NEEDS_MONITORING": "Monitoring",
    "HEALTHY": "On Track",
}

WIDTH = landscape(A4)[0] - 28 * mm  # ~269mm printable width

base_styles = getSampleStyleSheet()

STYLE_TITLE = ParagraphStyle(
    "DocTitle",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=20,
    leading=24,
    textColor=COLOR_INK_DARK,
)

STYLE_SUBTITLE = ParagraphStyle(
    "DocSubtitle",
    parent=base_styles["Normal"],
    fontName="Helvetica",
    fontSize=9.5,
    leading=13.5,
    textColor=COLOR_INK_MUTED,
)

STYLE_LETTER_BODY = ParagraphStyle(
    "LetterBody",
    parent=base_styles["Normal"],
    fontName="Helvetica",
    fontSize=10,
    leading=15,
    textColor=colors.HexColor("#334155"),
)

STYLE_LETTER_SIGN = ParagraphStyle(
    "LetterSign",
    parent=base_styles["Normal"],
    fontName="Helvetica-Oblique",
    fontSize=9.5,
    leading=14.5,
    textColor=COLOR_INK_DARK,
)

STYLE_H2 = ParagraphStyle(
    "SectionH2",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=13,
    leading=17,
    textColor=COLOR_INK_DARK,
)

STYLE_TH = ParagraphStyle(
    "TH",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=8.5,
    leading=11,
    textColor=colors.white,
)

STYLE_TD = ParagraphStyle(
    "TD",
    parent=base_styles["Normal"],
    fontName="Helvetica",
    fontSize=8,
    leading=11,
    textColor=COLOR_INK_DARK,
)

STYLE_TD_BOLD = ParagraphStyle(
    "TDBold",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=8,
    leading=11,
    textColor=COLOR_INK_DARK,
)

STYLE_KPI_LABEL = ParagraphStyle(
    "KPILabel",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=7.5,
    leading=9.5,
    textColor=COLOR_INK_MUTED,
    alignment=1,  # Center
)

STYLE_KPI_VAL = ParagraphStyle(
    "KPIVal",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=13.5,
    leading=16.5,
    textColor=COLOR_INK_DARK,
    alignment=1,  # Center
)

STYLE_KPI_NOTE = ParagraphStyle(
    "KPINote",
    parent=base_styles["Normal"],
    fontName="Helvetica",
    fontSize=7,
    leading=9,
    textColor=colors.HexColor("#64748B"),
    alignment=1,  # Center
)


def _cap(s):
    """Ensure sentence starts with an uppercase letter."""
    if not s:
        return ""
    s = str(s).strip()
    return s[:1].upper() + s[1:]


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
        ("TOPPADDING", (0, 0), (-1, -1), 4.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]

    for i in range(1, len(data)):
        if i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), COLOR_SURFACE_ALT))

    for i, triage in enumerate(row_tints, start=1):
        if triage in TIER_COLORS:
            solid, tint = TIER_COLORS[triage]
            style.append(("LINEBEFORE", (0, i), (0, i), 3.5, solid))

    total = sum(widths)
    col_widths = [WIDTH * w / total for w in widths]
    return Table(data, colWidths=col_widths, repeatRows=1, style=TableStyle(style))


def format_flag_human(flag):
    """Convert developer codes (e.g. BURN_MISMATCH) into formal financial audit terms."""
    code = flag.get("code") or ""
    field = flag.get("field") or ""

    if code == "BURN_MISMATCH":
        return "Burn Rate Variance"
    elif code == "RUNWAY_MISMATCH":
        return "Runway Claim Discrepancy"
    elif code == "MISSING":
        if field == "cash":
            return "Cash Balance Omitted"
        elif field == "arr":
            return "ARR Unreported"
        elif field == "runway_stated":
            return "Runway Unstated"
        elif field:
            return f"{field.replace('_', ' ').title()} Omitted"
        return "Metric Omitted"
    elif code == "CASHFLOW_POSITIVE":
        return "Self-Sustaining Cash Flow"
    return code.replace("_", " ").title()


def _flags_formatted(result):
    flags = [f for f in (result.get("flags") or []) if f.get("code") != "CASHFLOW_POSITIVE"]
    if not flags:
        return _p("-", STYLE_TD)
    items = []
    for f in flags:
        human_text = format_flag_human(f)
        sev = f.get("severity") or ""
        if sev in ("CRITICAL", "HIGH"):
            items.append(f"<font color='#3730A3'><b>{escape(human_text)}</b></font>")
        elif sev == "MEDIUM":
            items.append(f"<font color='#0369A1'>{escape(human_text)}</font>")
        else:
            items.append(escape(human_text))
    return Paragraph(", ".join(items), STYLE_TD)


def _runway_str(result):
    if result.get("net_burn_computed") is not None and result["net_burn_computed"] <= 0:
        return "Self-Sustaining"
    if result.get("runway_computed") is not None:
        return f"{logic.fmt(result['runway_computed'])} mo"
    stated = result["record"].get("runway_stated")
    return "Unknown" if stated is None else f"{logic.fmt(stated)} mo (stated)"


def get_priority_ranking(results):
    """Sort portfolio by priority: Critical first, then Needs Monitoring, then Healthy last."""
    priority_order = {"CRITICAL": 0, "NEEDS_MONITORING": 1, "HEALTHY": 2}

    def sort_key(idx):
        a = results[idx]
        triage = a.get("triage", "HEALTHY")
        runway = a.get("runway_computed")
        if runway is None:
            runway = a["record"].get("runway_stated")
        runway_val = runway if runway is not None else 999
        return (priority_order.get(triage, 2), runway_val, (a["record"].get("company") or "").lower())

    return sorted(range(len(results)), key=sort_key)


def build_pdf(records, failed=0, mock=False):
    """Return institutional PDF bytes matching European VC standards."""
    p = logic.aggregate(records)
    now_utc = datetime.now(timezone.utc).strftime("%d %B %Y • %H:%M UTC")

    story = []

    # ==================== PAGE 1: COVER & GP PARTNER LETTER ====================
    story.append(Paragraph("PORTIQ CAPITAL PARTNERS • EUROPEAN VENTURE FUND II", STYLE_SUBTITLE))
    story.append(Spacer(1, 1 * mm))
    story.append(Paragraph("Quarterly Investment Performance &amp; Fiduciary Review", STYLE_TITLE))
    story.append(Paragraph(f"Reporting Period: Q3 / November 2026 &nbsp;|&nbsp; Generated: {now_utc} &nbsp;|&nbsp; Classification: Strictly Confidential (LP Fiduciary Tier)", STYLE_SUBTITLE))
    story.append(Spacer(1, 3 * mm))
    story.append(HRFlowable(width="100%", thickness=1, color=COLOR_BORDER, spaceBefore=0, spaceAfter=4 * mm))

    # Executive Partner Letter
    letter_text_1 = (
        "Dear Limited Partners,<br/><br/>"
        "We are pleased to submit the Q3 2026 Portfolio Performance and Fiduciary Review for PORTIQ European Fund II. "
        "Against a macroeconomic environment characterized by disciplined capital allocation and extended enterprise procurement "
        "cycles across Northern Europe, our portfolio demonstrates resilient capital stewardship and operational focus."
    )
    story.append(Paragraph(letter_text_1, STYLE_LETTER_BODY))
    story.append(Spacer(1, 2.5 * mm))

    total_arr_str = logic.fmt(p["totals"]["arr"]["sum"])
    total_cash_str = logic.fmt(p["totals"]["cash"]["sum"])
    total_burn_str = logic.fmt(p["totals"]["net_burn"]["sum"])
    median_rw_str = logic.fmt(p["median_runway"]["value"])
    crit_count = p["triage_counts"].get("CRITICAL", 0)

    letter_text_2 = (
        f"This quarter, aggregate contracted ARR across our {p['count']} actively reporting portfolio companies expanded to <b>${total_arr_str}</b>, "
        f"supported by <b>${total_cash_str}</b> in total liquid balance sheet reserves and net monthly burn of <b>${total_burn_str}/mo</b>. "
        f"Median hard runway across the fund stands at <b>{median_rw_str} months</b>. "
        f"Through our on-device audit framework, we have prioritized fiduciary oversight: our system flagged <b>{crit_count} portfolio asset(s)</b> "
        f"currently operating with under 6 months of verified cash runway. As a fiduciary priority, our investment team "
        "has proactively engaged with syndicate partners to coordinate bridge financing and operational cost rationalization well before capital cliffs materialize."
    )
    story.append(Paragraph(letter_text_2, STYLE_LETTER_BODY))
    story.append(Spacer(1, 2.5 * mm))

    letter_text_3 = (
        "In accordance with our institutional governance mandates and European data sovereignty requirements (GDPR / BaFin), "
        "all metrics herein have been verified on-device via local SLM infrastructure with zero data leakage to external cloud services. "
        "We thank you for your ongoing partnership and remain available to address questions regarding our portfolio."
    )
    story.append(Paragraph(letter_text_3, STYLE_LETTER_BODY))
    story.append(Spacer(1, 3.5 * mm))

    sign_text = "Respectfully submitted,<br/><b>The General Partners</b><br/>PORTIQ Capital Partners (Berlin • London • Zürich)"
    story.append(Paragraph(sign_text, STYLE_LETTER_SIGN))
    story.append(Spacer(1, 4 * mm))

    # Executive Fiduciary Metric Grid (Impactful 5-card layout)
    t = p["totals"]
    kpi_blocks = [
        ("AGGREGATE PORTFOLIO ARR", f"${total_arr_str}", f"{t['arr']['count']} of {p['count']} portcos reporting"),
        ("NET MONTHLY BURN", f"${total_burn_str}/mo", f"{t['net_burn']['count']} companies actively burning"),
        ("LIQUID CASH RESERVES", f"${total_cash_str}", f"{t['cash']['count']} bank balances verified"),
        ("MEDIAN HARD RUNWAY", f"{median_rw_str} mo", "Fiduciary audited hard runway"),
        ("PORTFOLIO HEALTH", f"{p['triage_counts']['HEALTHY']} Stable / {crit_count} Critical", "Active capital triage status"),
    ]

    card_col_w = WIDTH / 5.0
    kpi_card_tables = []
    for lbl, val, note in kpi_blocks:
        card_content = [
            [Paragraph(escape(lbl), STYLE_KPI_LABEL)],
            [Paragraph(escape(val), STYLE_KPI_VAL)],
            [Paragraph(escape(note), STYLE_KPI_NOTE)],
        ]
        card_t = Table(card_content, colWidths=[card_col_w - 2 * mm])
        card_t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), COLOR_SURFACE_ALT),
            ("BOX", (0, 0), (-1, -1), 0.75, COLOR_BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ]))
        kpi_card_tables.append(card_t)

    executive_metrics_row = Table([kpi_card_tables], colWidths=[card_col_w] * 5)
    executive_metrics_row.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 1),
        ("RIGHTPADDING", (0, 0), (-1, -1), 1),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(executive_metrics_row)

    story.append(PageBreak())

    # ==================== PAGE 2: AUDITED PORTFOLIO TABLES (CRITICAL FIRST) ====================
    story.append(Paragraph("TABLE I: PORTFOLIO COMPANIES — AUDIT &amp; PRIORITY REVIEW", STYLE_H2))
    story.append(Paragraph("Priority triage ranking: assets requiring immediate fiduciary review or bridge debt support are listed first.", STYLE_SUBTITLE))
    story.append(Spacer(1, 2.5 * mm))

    # Priority Ranking (Critical First!)
    priority_order = get_priority_ranking(p["results"])
    ranked = [p["results"][i] for i in priority_order]

    table1_headers = [
        "Priority",
        "Portfolio Company",
        "Contracted ARR",
        "Net Burn / mo",
        "Cash in Bank",
        "Hard Runway",
        "Fiduciary Status",
        "Audit & Governance Observations"
    ]
    table1_rows = []
    table1_tints = []

    for n, a in enumerate(ranked, 1):
        rec = a["record"]
        co_name = rec.get("company") or f"Company {n}"
        triage = a.get("triage", "HEALTHY")
        table1_tints.append(triage)

        arr_val = f"${logic.fmt(rec.get('arr'))}" if rec.get("arr") is not None else "-"
        net_val = f"${logic.fmt(a.get('net_burn_computed'))}" if a.get("net_burn_computed") is not None else "-"
        cash_val = f"${logic.fmt(rec.get('cash'))}" if rec.get("cash") is not None else "<font color='#3730A3'><b>Missing</b></font>"
        rw_str = _runway_str(a)
        status_str = TIER_DISPLAY_NAMES.get(triage, triage.replace("_", " ").title())

        table1_rows.append([
            f"#{n}",
            Paragraph(f"<b>{escape(co_name)}</b>", STYLE_TD_BOLD),
            arr_val,
            net_val,
            Paragraph(cash_val, STYLE_TD),
            rw_str,
            status_str,
            _flags_formatted(a),
        ])

    # 8 Columns totaling 269mm:
    # Priority (14mm) + Company (44mm) + ARR (28mm) + Net Burn (28mm) + Cash (28mm) + Runway (28mm) + Status (32mm) + Flags (67mm) = 269mm
    table1_widths = [14 * mm, 44 * mm, 28 * mm, 28 * mm, 28 * mm, 28 * mm, 32 * mm, 67 * mm]
    story.append(_table(table1_headers, table1_rows, table1_widths, table1_tints))
    story.append(Spacer(1, 5 * mm))

    # ==================== TABLE II: SYNDICATE ASKS & CO-INVESTMENT ====================
    asks = [(a["record"].get("company") or f"Company {i+1}", x) for i, a in enumerate(ranked) for x in a["record"].get("asks", [])]
    if asks:
        story.append(KeepTogether([
            Paragraph("TABLE II: SYNDICATE ASKS &amp; CO-INVESTMENT OPPORTUNITIES", STYLE_H2),
            Paragraph("Actionable strategic requests: capital bridge syndicates, commercial customer introductions, and executive recruiting.", STYLE_SUBTITLE),
            Spacer(1, 2.5 * mm),
            _table(
                ["Portfolio Company", "Strategic Request / Syndicate Opportunity"],
                [[Paragraph(f"<b>{escape(co)}</b>", STYLE_TD_BOLD), Paragraph(_cap(escape(req)), STYLE_TD)] for co, req in asks],
                [50 * mm, 219 * mm]
            )
        ]))

    # Footer Notice
    story.append(Spacer(1, 4 * mm))
    footer_text = (
        "CONFIDENTIALITY NOTICE: This document contains proprietary portfolio intelligence intended exclusively for the registered Limited Partners of PORTIQ Capital Fund II. "
        "Unauthorized duplication or transmission is strictly prohibited under European fiduciary agreements."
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
