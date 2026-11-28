"""Quarterly report PDF. Layout only: every number comes from logic.py."""
import io
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import logic

SOLID = {"HEALTHY": colors.HexColor("#2e9e5b"), "NEEDS_MONITORING": colors.HexColor("#e9a319"),
         "CRITICAL": colors.HexColor("#c62828")}
TINT = {"HEALTHY": colors.HexColor("#e5f5ec"), "NEEDS_MONITORING": colors.HexColor("#fff4de"),
        "CRITICAL": colors.HexColor("#fdecec")}
TIER_LABELS = {"HEALTHY": "Doing great", "NEEDS_MONITORING": "Needs monitoring",
               "CRITICAL": "Doing badly"}
GRID = colors.HexColor("#d5d9e0")
WIDTH = landscape(A4)[0] - 24 * mm

styles = getSampleStyleSheet()
H1, H2, BODY = styles["Title"], styles["Heading2"], styles["BodyText"]
SMALL = styles["BodyText"].clone("small", fontSize=7.5, leading=9)
HEAD = SMALL.clone("head", fontName="Helvetica-Bold")


def _p(text, style=SMALL):
    return Paragraph(escape(str(text)), style)


def _table(header, rows, widths, row_colors=()):
    data = [[_p(c, HEAD) for c in header]] + [[_p(c) for c in r] for r in rows]
    style = [("GRID", (0, 0), (-1, -1), 0.5, GRID), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef0f3"))]
    for i, triage in enumerate(row_colors, start=1):
        style.append(("BACKGROUND", (0, i), (-1, i), TINT[triage]))
        style.append(("LINEBEFORE", (0, i), (0, i), 5, SOLID[triage]))
    total = sum(widths)
    return Table(data, colWidths=[WIDTH * w / total for w in widths],
                 repeatRows=1, style=TableStyle(style))


def _flags(result):
    return ", ".join(f["code"] + (f" ({f['field']})" if f["code"] == "MISSING" else "")
                     for f in result["flags"]) or "-"


def _runway(result):
    if result["net_burn_computed"] is not None and result["net_burn_computed"] <= 0:
        return "cash-flow positive"
    if result["runway_computed"] is not None:
        return f"{logic.fmt(result['runway_computed'])} (computed)"
    stated = result["record"]["runway_stated"]
    return "unknown" if stated is None else f"{logic.fmt(stated)} (stated only)"


def build_pdf(records, failed=0, mock=False):
    """Return PDF bytes covering every record passed in."""
    p = logic.aggregate(records)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story = [Paragraph("PORTIQ Quarterly Portfolio Report", H1),
             _p(f"Generated {now}. Companies: {p['count']}.", BODY)]

    def warn(text):
        story.append(Paragraph(f"<font color='#c62828'><b>{escape(text)}</b></font>", BODY))

    if mock:
        warn("Generated in MOCK mode. Do not treat as real results.")
    if failed:
        warn(f"{failed} update(s) failed extraction and are NOT in this report.")
    if p["duplicates"]:
        warn("Same company appears more than once and is counted each time: "
             + ", ".join(p["duplicates"]))

    if p["count"]:
        story.append(Paragraph("Portfolio summary", H2))
        tiers = list(TIER_LABELS)
        story.append(Table(
            [[f"{TIER_LABELS[t]}: {p['triage_counts'][t]}" for t in tiers]],
            colWidths=[WIDTH / 3] * 3,
            style=TableStyle(
                [("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
                 ("TEXTCOLOR", (1, 0), (1, 0), colors.black),
                 ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                 ("ALIGN", (0, 0), (-1, -1), "CENTER")]
                + [("BACKGROUND", (i, 0), (i, 0), SOLID[t]) for i, t in enumerate(tiers)])))
        story.append(Spacer(1, 3 * mm))

        t, med = p["totals"], p["median_runway"]
        metrics = [("Total ARR", t["arr"]), ("Total MRR", t["mrr"]), ("Total cash", t["cash"]),
                   ("Total net burn / month (computed)", t["net_burn"])]
        rows = [[label, logic.fmt(v["sum"]), f"{v['count']} of {p['count']}"] for label, v in metrics]
        rows.append(["Median runway, months (computed)", logic.fmt(med["value"]),
                     f"{med['count']} of {p['count']}"])
        story.append(_table(["Metric", "Value", "Companies included"], rows, [3, 2, 2]))
        story.append(_p("Totals add figures as stated, with no currency conversion. "
                        "Net burn includes only companies that are burning cash."))

        story.append(Paragraph("Ranking, best to worst", H2))
        ranked = [p["results"][i] for i in p["ranking"]]
        story.append(_table(
            ["#", "Company", "Status", "Runway (months)", "Flags"],
            [[n, a["record"]["company"] or "-", a["triage"].replace("_", " "),
              _runway(a), _flags(a)] for n, a in enumerate(ranked, 1)],
            [0.4, 2.2, 1.6, 1.6, 4.2], [a["triage"] for a in ranked]))

        if p["flag_counts"]:
            story.append(Paragraph("Flags across the portfolio", H2))
            story.append(_table(["Flag", "Companies"], sorted(
                p["flag_counts"].items(), key=lambda kv: (-kv[1], kv[0])), [4, 1]))

        story.append(Paragraph("Company figures", H2))
        story.append(_table(
            ["Company", "ARR", "MRR", "Gross burn", "Net burn (stated)", "Net burn (computed)",
             "Cash", "Runway (stated)", "Runway (computed)"],
            [[a["record"]["company"] or "-"]
             + [logic.fmt(a["record"][k]) for k in ("arr", "mrr", "gross_burn", "net_burn_stated")]
             + [logic.fmt(a["net_burn_computed"]), logic.fmt(a["record"]["cash"]),
                logic.fmt(a["record"]["runway_stated"]), logic.fmt(a["runway_computed"])]
             for a in ranked],
            [2.2, 1.2, 1.1, 1.1, 1.1, 1.1, 1.2, .9, 1]))

        asks = [(a["record"]["company"] or "-", x) for a in ranked for x in a["record"]["asks"]]
        if asks:
            story.append(Paragraph("Founder asks", H2))
            story.append(_table(["Company", "Ask"], asks, [1, 4]))

    out = io.BytesIO()
    SimpleDocTemplate(out, pagesize=landscape(A4), title="PORTIQ Quarterly Portfolio Report",
                      leftMargin=12 * mm, rightMargin=12 * mm,
                      topMargin=12 * mm, bottomMargin=12 * mm).build(story)
    return out.getvalue()
