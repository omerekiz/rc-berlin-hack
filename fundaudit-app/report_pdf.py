"""PORTIQ: Institutional Quarterly Portfolio Report Generator (PDF)
Format: Vertical A4 (Portrait) conforming to ILPA and European Private Wealth standards.
Engineered with a symmetrical 180mm Swiss typographic grid and unified obsidian palette.
"""
import io
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import logic

# Unified High Finance Palette (Pure Carbon Obsidian, Cool Slate, No Navy)
COLOR_INK_DARK = colors.HexColor("#111827")
COLOR_INK_MUTED = colors.HexColor("#4B5563")
COLOR_INK_FAINT = colors.HexColor("#9CA3AF")
COLOR_BORDER = colors.HexColor("#E5E7EB")
COLOR_BORDER_HAIRLINE = colors.HexColor("#F3F4F6")
COLOR_TH_BG = colors.HexColor("#F9FAFB")
COLOR_ROW_ALT = colors.HexColor("#F9FAFB")

# Restrained Fiduciary Status Colors
COLOR_BURGUNDY_DARK = colors.HexColor("#881337")
COLOR_BURGUNDY_TINT = colors.HexColor("#FFF1F2")
COLOR_AZURE_DARK = colors.HexColor("#0284C7")
COLOR_AZURE_TINT = colors.HexColor("#F0F9FF")
COLOR_SLATE_DARK = colors.HexColor("#475467")
COLOR_SLATE_TINT = colors.HexColor("#F9FAFB")

TIER_COLORS = {
    "CRITICAL": (COLOR_BURGUNDY_DARK, COLOR_BURGUNDY_TINT),
    "NEEDS_MONITORING": (COLOR_AZURE_DARK, COLOR_AZURE_TINT),
    "HEALTHY": (COLOR_SLATE_DARK, COLOR_SLATE_TINT),
}

TIER_DISPLAY_NAMES = {
    "CRITICAL": "Critical Attention",
    "NEEDS_MONITORING": "Monitoring",
    "HEALTHY": "On Track",
}

# Vertical A4 Dimensions (210mm x 297mm)
# Margins: 15mm left and right -> Exact 180mm Content Width
PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 15 * mm
WIDTH = PAGE_WIDTH - 2 * MARGIN  # Exactly 180mm

base_styles = getSampleStyleSheet()

STYLE_TITLE = ParagraphStyle(
    "DocTitle",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=16,
    leading=20,
    textColor=COLOR_INK_DARK,
)

STYLE_MEMO_HEADER_LEFT = ParagraphStyle(
    "MemoHeaderLeft",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=8,
    leading=11,
    textColor=COLOR_INK_MUTED,
    alignment=0,
)

STYLE_MEMO_HEADER_RIGHT = ParagraphStyle(
    "MemoHeaderRight",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=8,
    leading=11,
    textColor=COLOR_INK_MUTED,
    alignment=2,
)

STYLE_LETTER_BODY = ParagraphStyle(
    "LetterBody",
    parent=base_styles["Normal"],
    fontName="Helvetica",
    fontSize=8.5,
    leading=13.5,
    textColor=colors.HexColor("#1F2937"),
)

STYLE_LETTER_SIGN = ParagraphStyle(
    "LetterSign",
    parent=base_styles["Normal"],
    fontName="Helvetica",
    fontSize=8.5,
    leading=13,
    textColor=COLOR_INK_DARK,
)

STYLE_H2 = ParagraphStyle(
    "SectionH2",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=11.5,
    leading=15,
    textColor=COLOR_INK_DARK,
)

STYLE_SUBTITLE = ParagraphStyle(
    "DocSubtitle",
    parent=base_styles["Normal"],
    fontName="Helvetica",
    fontSize=8,
    leading=11,
    textColor=COLOR_INK_MUTED,
)

# Table Header Styles
STYLE_TH_LEFT = ParagraphStyle(
    "THLeft",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=7,
    leading=9,
    textColor=COLOR_INK_MUTED,
    alignment=0,
)

STYLE_TH_RIGHT = ParagraphStyle(
    "THRight",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=7,
    leading=9,
    textColor=COLOR_INK_MUTED,
    alignment=2,
)

# Table Cell Styles
STYLE_TD_LEFT = ParagraphStyle(
    "TDLeft",
    parent=base_styles["Normal"],
    fontName="Helvetica",
    fontSize=7.5,
    leading=10,
    textColor=COLOR_INK_DARK,
    alignment=0,
)

STYLE_TD_BOLD = ParagraphStyle(
    "TDBold",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=7.5,
    leading=10,
    textColor=COLOR_INK_DARK,
    alignment=0,
)

STYLE_TD_RIGHT = ParagraphStyle(
    "TDRight",
    parent=base_styles["Normal"],
    fontName="Helvetica",
    fontSize=7.5,
    leading=10,
    textColor=COLOR_INK_DARK,
    alignment=2,
)

STYLE_TD_RIGHT_BOLD = ParagraphStyle(
    "TDRightBold",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=7.5,
    leading=10,
    textColor=COLOR_INK_DARK,
    alignment=2,
)

# Executive Snapshot Styles
STYLE_KPI_CAT = ParagraphStyle(
    "KPICat",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=6.5,
    leading=8.5,
    textColor=COLOR_INK_MUTED,
    alignment=0,
)

STYLE_KPI_NUM = ParagraphStyle(
    "KPINum",
    parent=base_styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=12,
    leading=15,
    textColor=COLOR_INK_DARK,
    alignment=0,
)

STYLE_KPI_CTX = ParagraphStyle(
    "KPICtx",
    parent=base_styles["Normal"],
    fontName="Helvetica",
    fontSize=6.5,
    leading=8.5,
    textColor=COLOR_INK_FAINT,
    alignment=0,
)


def _cap(s):
    """Ensure sentence starts with an uppercase letter."""
    if not s:
        return ""
    s = str(s).strip()
    return s[:1].upper() + s[1:]


def format_flag_human(flag):
    """Convert developer codes into formal financial audit terms."""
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
        return Paragraph("<font color='#9CA3AF'>-</font>", STYLE_TD_LEFT)
    items = []
    for f in flags:
        human_text = format_flag_human(f)
        sev = f.get("severity") or ""
        if sev in ("CRITICAL", "HIGH"):
            items.append(f"<font color='#881337'><b>{escape(human_text)}</b></font>")
        elif sev == "MEDIUM":
            items.append(f"<font color='#0284C7'>{escape(human_text)}</font>")
        else:
            items.append(escape(human_text))
    return Paragraph(", ".join(items), STYLE_TD_LEFT)


def _runway_str(result):
    if result.get("net_burn_computed") is not None and result["net_burn_computed"] <= 0:
        return "Self-Sustaining"
    if result.get("runway_computed") is not None:
        return f"{logic.fmt(result['runway_computed'])} mo"
    stated = result["record"].get("runway_stated")
    return "Unknown" if stated is None else f"{logic.fmt(stated)} mo"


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
    """Return institutional PDF bytes in Vertical A4 format."""
    p = logic.aggregate(records)
    now_utc = datetime.now(timezone.utc).strftime("%d %B %Y • %H:%M UTC")

    story = []

    # ==================== PAGE 1: COVER & GP PARTNER MEMORANDUM ====================
    # Symmetrical 180mm Memo Header Bar
    memo_top = [
        [
            Paragraph("<b>RC BERLIN VENTURES</b> &nbsp;|&nbsp; EUROPEAN VENTURE FUND II, L.P.", STYLE_MEMO_HEADER_LEFT),
            Paragraph(f"<b>REPORTING PERIOD:</b> Q3 2026 &nbsp;|&nbsp; {now_utc}", STYLE_MEMO_HEADER_RIGHT),
        ]
    ]
    t_top = Table(memo_top, colWidths=[115 * mm, 65 * mm])
    t_top.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(t_top)
    story.append(Spacer(1, 1 * mm))
    story.append(HRFlowable(width=WIDTH, thickness=1.25, color=COLOR_INK_DARK, spaceBefore=0, spaceAfter=3 * mm))

    story.append(Paragraph("Quarterly Portfolio Performance &amp; Capital Health Review", STYLE_TITLE))
    story.append(Paragraph("Memorandum to the Limited Partners • ILPA Standard Attribution &amp; Capital Stewardship", STYLE_SUBTITLE))
    story.append(Spacer(1, 3.5 * mm))

    # Executive Partner Letter
    letter_text_1 = (
        "<b>Dear Limited Partners,</b><br/><br/>"
        "We are pleased to present the Q3 2026 Portfolio Performance and Capital Health Review for RC Berlin Ventures European Fund II, L.P. "
        "The broader European venture landscape continues to demonstrate a decisive flight to capital efficiency, with institutional "
        "investors prioritizing disciplined unit economics over unhedged growth. Against an extended enterprise procurement cycle across "
        "Northern Europe and the DACH region, our portfolio companies have demonstrated commendable capital stewardship and operational resilience."
    )
    story.append(Paragraph(letter_text_1, STYLE_LETTER_BODY))
    story.append(Spacer(1, 2.5 * mm))

    total_arr_str = logic.fmt(p["totals"]["arr"]["sum"])
    total_cash_str = logic.fmt(p["totals"]["cash"]["sum"])
    total_burn_str = logic.fmt(p["totals"]["net_burn"]["sum"])
    median_rw_str = logic.fmt(p["median_runway"]["value"])
    crit_count = p["triage_counts"].get("CRITICAL", 0)
    holding_noun = f"{crit_count} portfolio holding" if crit_count == 1 else f"{crit_count} portfolio holdings"

    letter_text_2 = (
        f"For the period ended September 30, 2026, aggregate contracted ARR across our {p['count']} actively reporting holdings expanded to "
        f"<b>${total_arr_str}</b>, backed by <b>${total_cash_str}</b> in aggregate liquid balance sheet reserves. Net operational burn across "
        f"the fund remained tightly managed at <b>${total_burn_str}/mo</b>, yielding a fund-wide median hard runway of <b>{median_rw_str} months</b>. "
        f"In accordance with our fiduciary risk framework, our on-device audit identified <b>{holding_noun}</b> currently "
        f"operating with fewer than 6 months of verified cash runway. In response, our partnership has proactively initiated syndicate bridge "
        "structuring and cost rationalization measures well ahead of cash depletion to avoid distressed financing."
    )
    story.append(Paragraph(letter_text_2, STYLE_LETTER_BODY))
    story.append(Spacer(1, 2.5 * mm))

    letter_text_3 = (
        "In strict compliance with European regulatory standards (GDPR Art. 28 / BaFin guidelines) and institutional LP side-letter covenants, "
        "all metrics and discrepancies detailed in this report were extracted and verified locally using air-gapped on-premise Small Language Model (SLM) "
        "infrastructure with zero portfolio data transmitted to third-party cloud vendors. We thank you for your ongoing partnership."
    )
    story.append(Paragraph(letter_text_3, STYLE_LETTER_BODY))
    story.append(Spacer(1, 3.5 * mm))

    sign_text = "Respectfully submitted on behalf of the General Partnership,<br/><b>The Investment &amp; Portfolio Committee</b> • RC Berlin Ventures (Berlin • London • Zürich)"
    story.append(Paragraph(sign_text, STYLE_LETTER_SIGN))
    story.append(Spacer(1, 4.5 * mm))

    # ==================== EXECUTIVE FUND PERFORMANCE SNAPSHOT ====================
    # Exact 180mm Width (5 Columns x 36mm)
    t = p["totals"]
    kpi_cols = [
        ("PORTFOLIO ARR", f"${total_arr_str}", f"{t['arr']['count']} of {p['count']} reporting"),
        ("NET CASH BURN", f"${total_burn_str}/mo", f"{t['net_burn']['count']} portcos burning"),
        ("LIQUID RESERVES", f"${total_cash_str}", f"{t['cash']['count']} cash verified"),
        ("MEDIAN RUNWAY", f"{median_rw_str} Mo", "Audited hard runway"),
        ("CAPITAL HEALTH", f"{p['triage_counts']['HEALTHY']} Stable / {crit_count} Crit", "Triage distribution"),
    ]

    col_w = WIDTH / 5.0  # Exactly 36mm each
    snapshot_cells = []
    for lbl, val, note in kpi_cols:
        cell_content = [
            Paragraph(escape(lbl), STYLE_KPI_CAT),
            Spacer(1, 1 * mm),
            Paragraph(escape(val), STYLE_KPI_NUM),
            Spacer(1, 1 * mm),
            Paragraph(escape(note), STYLE_KPI_CTX),
        ]
        snapshot_cells.append(cell_content)

    snapshot_table = Table([snapshot_cells], colWidths=[col_w] * 5)
    snapshot_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), COLOR_TH_BG),
        ("BOX", (0, 0), (-1, -1), 1, COLOR_INK_DARK),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(snapshot_table)

    story.append(PageBreak())

    # ==================== PAGE 2: AUDITED FINANCIAL ACCOUNTING TABLES ====================
    story.append(Paragraph("TABLE I: PORTFOLIO COMPANIES: AUDIT &amp; CAPITAL HEALTH REVIEW", STYLE_H2))
    story.append(Paragraph("Classified by capital urgency: holdings requiring immediate bridge financing or governance review are listed first.", STYLE_SUBTITLE))
    story.append(Spacer(1, 2.5 * mm))

    # Priority Ranking (Critical First!)
    priority_order = get_priority_ranking(p["results"])
    ranked = [p["results"][i] for i in priority_order]

    # Clean Financial Accounting Headers (Right-aligned monetary values)
    table1_headers = [
        Paragraph("#", STYLE_TH_LEFT),
        Paragraph("PORTFOLIO COMPANY", STYLE_TH_LEFT),
        Paragraph("ARR", STYLE_TH_RIGHT),
        Paragraph("NET BURN", STYLE_TH_RIGHT),
        Paragraph("CASH", STYLE_TH_RIGHT),
        Paragraph("RUNWAY", STYLE_TH_RIGHT),
        Paragraph("STATUS", STYLE_TH_LEFT),
        Paragraph("AUDIT OBSERVATIONS", STYLE_TH_LEFT),
    ]

    # Exact 180mm Width Split: 8 + 37 + 21 + 21 + 21 + 17 + 22 + 33 = 180mm
    table1_widths = [8 * mm, 37 * mm, 21 * mm, 21 * mm, 21 * mm, 17 * mm, 22 * mm, 33 * mm]
    table1_rows = []
    t1_styles = [
        ("LINEABOVE", (0, 0), (-1, 0), 1, COLOR_INK_DARK),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, COLOR_INK_DARK),
        ("BACKGROUND", (0, 0), (-1, 0), COLOR_TH_BG),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]

    for n, a in enumerate(ranked, 1):
        rec = a["record"]
        co_name = rec.get("company") or f"Company {n}"
        triage = a.get("triage", "HEALTHY")
        is_crit = triage == "CRITICAL"

        arr_val = f"${logic.fmt(rec.get('arr'))}" if rec.get("arr") is not None else "-"
        net_val = f"${logic.fmt(a.get('net_burn_computed'))}" if a.get("net_burn_computed") is not None else "-"
        cash_val = f"${logic.fmt(rec.get('cash'))}" if rec.get("cash") is not None else "<font color='#881337'><b>Missing</b></font>"
        rw_str = _runway_str(a)
        status_str = TIER_DISPLAY_NAMES.get(triage, triage.replace("_", " ").title())

        # Clean status formatting
        if is_crit:
            status_p = Paragraph(f"<font color='#881337'><b>{escape(status_str)}</b></font>", STYLE_TD_LEFT)
        elif triage == "NEEDS_MONITORING":
            status_p = Paragraph(f"<font color='#0284C7'>{escape(status_str)}</font>", STYLE_TD_LEFT)
        else:
            status_p = Paragraph(f"<font color='#475467'>{escape(status_str)}</font>", STYLE_TD_LEFT)

        row_idx = len(table1_rows) + 1  # 1-based index (header is 0)

        # Alternating subtle row color
        if row_idx % 2 == 0:
            t1_styles.append(("BACKGROUND", (0, row_idx), (-1, row_idx), COLOR_ROW_ALT))

        # Thin hairline divider between rows
        t1_styles.append(("LINEBELOW", (0, row_idx), (-1, row_idx), 0.25, COLOR_BORDER_HAIRLINE))

        # Critical row highlight: dark burgundy left indicator bar
        if is_crit:
            t1_styles.append(("LINEBEFORE", (0, row_idx), (0, row_idx), 3, COLOR_BURGUNDY_DARK))
            t1_styles.append(("BACKGROUND", (0, row_idx), (-1, row_idx), colors.HexColor("#FFFDFD")))

        table1_rows.append([
            Paragraph(f"{n}", STYLE_TD_LEFT),
            Paragraph(f"<b>{escape(co_name)}</b>", STYLE_TD_BOLD),
            Paragraph(arr_val, STYLE_TD_RIGHT_BOLD),
            Paragraph(net_val, STYLE_TD_RIGHT),
            Paragraph(cash_val, STYLE_TD_RIGHT),
            Paragraph(rw_str, STYLE_TD_RIGHT_BOLD),
            status_p,
            _flags_formatted(a),
        ])

    # Bottom table rule
    t1_styles.append(("LINEBELOW", (0, len(table1_rows)), (-1, len(table1_rows)), 1, COLOR_INK_DARK))

    t1_final = Table([table1_headers] + table1_rows, colWidths=table1_widths, repeatRows=1)
    t1_final.setStyle(TableStyle(t1_styles))
    story.append(t1_final)
    story.append(Spacer(1, 5 * mm))

    # ==================== TABLE II: SYNDICATE ASKS & CO-INVESTMENT ====================
    asks = [(a["record"].get("company") or f"Company {i+1}", x) for i, a in enumerate(ranked) for x in a["record"].get("asks", [])]
    if asks:
        t2_headers = [
            Paragraph("PORTFOLIO COMPANY", STYLE_TH_LEFT),
            Paragraph("STRATEGIC REQUEST &amp; SYNDICATE CO-INVESTMENT OPPORTUNITY", STYLE_TH_LEFT),
        ]
        # Exact 180mm Width: 45mm + 135mm = 180mm
        t2_widths = [45 * mm, 135 * mm]
        t2_rows = []
        t2_styles = [
            ("LINEABOVE", (0, 0), (-1, 0), 1, COLOR_INK_DARK),
            ("LINEBELOW", (0, 0), (-1, 0), 0.5, COLOR_INK_DARK),
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_TH_BG),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 3),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ]

        for idx, (co, req) in enumerate(asks, 1):
            if idx % 2 == 0:
                t2_styles.append(("BACKGROUND", (0, idx), (-1, idx), COLOR_ROW_ALT))
            t2_styles.append(("LINEBELOW", (0, idx), (-1, idx), 0.25, COLOR_BORDER_HAIRLINE))
            t2_rows.append([
                Paragraph(f"<b>{escape(co)}</b>", STYLE_TD_BOLD),
                Paragraph(_cap(escape(req)), STYLE_TD_LEFT),
            ])

        t2_styles.append(("LINEBELOW", (0, len(t2_rows)), (-1, len(t2_rows)), 1, COLOR_INK_DARK))

        t2_final = Table([t2_headers] + t2_rows, colWidths=t2_widths, repeatRows=1)
        t2_final.setStyle(TableStyle(t2_styles))

        story.append(KeepTogether([
            Paragraph("TABLE II: SYNDICATE ASKS &amp; CO-INVESTMENT OPPORTUNITIES", STYLE_H2),
            Paragraph("Actionable requests: syndicate bridge co-investments, enterprise customer introductions, and executive talent.", STYLE_SUBTITLE),
            Spacer(1, 2.5 * mm),
            t2_final,
        ]))

    # Symmetrical Footer Notice (Exact 180mm)
    story.append(Spacer(1, 4 * mm))
    footer_text = (
        "CONFIDENTIALITY NOTICE: This document contains proprietary portfolio intelligence intended exclusively for registered Limited Partners of RC Berlin Ventures European Fund II. "
        "Unauthorized reproduction, transmission, or dissemination is strictly prohibited under European fiduciary covenants."
    )
    story.append(Paragraph(footer_text, STYLE_SUBTITLE))

    # Compile Vertical A4 Document (210mm x 297mm)
    out = io.BytesIO()
    doc = SimpleDocTemplate(
        out,
        pagesize=A4,
        title="RC Berlin Ventures Quarterly Investment Performance Report",
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )
    doc.build(story)
    return out.getvalue()
