"""Deterministic FundAudit logic: parsing, arithmetic, flags and triage.

The model only extracts fields. Everything numeric happens here.
"""
import json
import math
import re

FIELDS = ["company", "arr", "mrr", "gross_burn", "net_burn_stated", "cash",
          "runway_stated", "highlights", "lowlights", "asks"]
NUMBER_FIELDS = ["arr", "mrr", "gross_burn", "net_burn_stated", "cash", "runway_stated"]
LIST_FIELDS = ["highlights", "lowlights", "asks"]

# Burn mismatch tolerance: flag when the difference exceeds EITHER 10 percent
# of the computed net burn or 2000 absolute.
BURN_REL_TOL = 0.10
BURN_ABS_TOL = 2000
RUNWAY_TOL_MONTHS = 1.5

MISSING_RULES = [  # field, severity
    ("cash", "CRITICAL"),
    ("runway_stated", "HIGH"),
    ("arr", "MEDIUM"),
]

LABELS = {
    "arr": "ARR",
    "mrr": "MRR",
    "gross_burn": "monthly gross burn",
    "net_burn_stated": "monthly net burn",
    "cash": "current cash in the bank",
    "runway_stated": "runway in months",
}


# ---------------------------------------------------------------- parsing

def to_number(value):
    """Coerce a value to int/float or None. Never raises."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        # drop NaN / Infinity (ints are always finite)
        return value if isinstance(value, int) or math.isfinite(value) else None
    if isinstance(value, str):
        s = value.strip().replace(",", "").replace("_", "")
        if not s:
            return None
        try:
            f = float(s)
        except ValueError:
            return None
        if not math.isfinite(f):
            return None
        return int(f) if f.is_integer() else f
    return None


def normalize(obj):
    """Return a record with exactly FIELDS, typed sanely."""
    obj = obj if isinstance(obj, dict) else {}
    rec = {}
    company = obj.get("company")
    rec["company"] = company.strip() if isinstance(company, str) else None
    for k in NUMBER_FIELDS:
        rec[k] = to_number(obj.get(k))
    for k in LIST_FIELDS:
        v = obj.get(k)
        if isinstance(v, str):
            v = [v] if v.strip() else []
        if not isinstance(v, list):
            v = []
        rec[k] = [str(x).strip() for x in v if x is not None and str(x).strip()]
    return rec


# Qwen's nested "financial_metrics" names, mapped to the app's flat fields.
QWEN_METRICS = {"arr": "arr", "mrr": "mrr", "gross_burn": "gross_burn_monthly",
                "net_burn_stated": "net_burn_monthly", "cash": "cash_in_bank",
                "runway_stated": "runway_months"}


def _phrase(item):
    """Founder asks may be plain strings or objects with a description."""
    if isinstance(item, dict):
        return item.get("description") or item.get("ask") or item.get("text")
    return item


def from_qwen(obj):
    """Keep only extracted facts. The model's own flags, health label and
    summary are ignored: Python decides those."""
    metrics = obj["financial_metrics"]
    flat = {"company": obj.get("company_name") or obj.get("company")}
    for field, source in QWEN_METRICS.items():
        value = metrics.get(source)
        if isinstance(value, dict):
            value = None if value.get("is_missing") is True else value.get("value")
        flat[field] = value
    for field, source in (("highlights", "highlights"), ("lowlights", "lowlights"),
                          ("asks", "founder_asks")):
        items = obj.get(source)
        flat[field] = [_phrase(x) for x in items] if isinstance(items, list) else []
    return flat


_NUMBER = re.compile(r"(\d(?:[\d.,']*\d)?)\s*(k|tsd|thousand|mio|mn|million|m|bn|billion)?(?![a-z])",
                     re.IGNORECASE)
_SCALE = {"k": 1e3, "tsd": 1e3, "thousand": 1e3, "m": 1e6, "mn": 1e6, "mio": 1e6,
          "million": 1e6, "bn": 1e9, "billion": 1e9}


def numbers_in_text(text):
    """Every value a number written in the text could mean (1.9 Mio, 15.000, 40k)."""
    found = set()
    for digits, suffix in _NUMBER.findall(text or ""):
        digits = digits.replace("'", "")
        readings = [digits.replace(",", "").replace(".", "")]  # separators as thousands
        cut_at = max(digits.rfind("."), digits.rfind(","))
        if cut_at >= 0:  # last separator as the decimal point
            readings.append(digits[:cut_at].replace(",", "").replace(".", "")
                            + "." + digits[cut_at + 1:])
        for reading in readings:
            found.add(round(float(reading) * _SCALE.get(suffix.lower(), 1), 2))
    return found


def drop_unwritten_net_burn(record, text):
    """A 'stated' net burn must be written in the update. Otherwise the model
    calculated it, so it is removed."""
    value = record.get("net_burn_stated")
    if value is not None and round(float(abs(value)), 2) not in numbers_in_text(text):
        record = {**record, "net_burn_stated": None}
    return record


def parse_model_output(raw):
    """Parse the model reply. Returns (record or None, error or None)."""
    if not isinstance(raw, str) or not raw.strip():
        return None, "empty model output"
    candidates = [raw.strip()]
    start = raw.find('{')
    end = raw.rfind('}')
    if start != -1 and end != -1 and end > start:
        candidates.append(raw[start:end+1])
    for c in candidates:
        try:
            obj = json.loads(c)
        except (ValueError, TypeError):
            continue
        if not isinstance(obj, dict):
            continue
        if isinstance(obj.get("financial_metrics"), dict):
            return normalize(from_qwen(obj)), None
        if any(key in obj for key in FIELDS):
            return normalize(obj), None
    return None, "invalid model output"


# "Q2 2026", "Q2/2026", "Q2-2026", "Q3 / November 2026"
_QUARTER = re.compile(r"\bQ([1-4])(?:\s*/\s*[A-Za-z]+)?[\s/\-]*(20\d\d)\b", re.IGNORECASE)


def report_quarter(text):
    """Which quarter an update covers, as "2026-Q3", or "" if unclear.

    A single quarter in the first line wins; otherwise the whole text must name
    exactly one quarter."""
    lines = (text or "").strip().splitlines()
    for part in (lines[0] if lines else "", text or ""):
        found = {f"{year}-Q{q}" for q, year in _QUARTER.findall(part)}
        if len(found) == 1:
            return found.pop()
    return ""


# ---------------------------------------------------------------- analysis

def _flag(code, severity, message, field=None):
    return {"code": code, "severity": severity, "message": message, "field": field}


def analyze(record):
    """Compute derived metrics, flags and triage for a normalized record."""
    rec = normalize(record)
    gross, mrr, cash = rec["gross_burn"], rec["mrr"], rec["cash"]
    nb_stated, rw_stated = rec["net_burn_stated"], rec["runway_stated"]

    net_burn_computed = None
    if gross is not None and mrr is not None:
        net_burn_computed = gross - mrr
    elif nb_stated is not None:
        net_burn_computed = nb_stated

    runway_computed = None
    effective_burn = net_burn_computed if net_burn_computed is not None else nb_stated
    if cash is not None and effective_burn is not None and effective_burn > 0:
        runway_computed = cash / effective_burn  # unrounded for thresholds

    flags = []
    for field, sev in MISSING_RULES:
        if field == "runway_stated" and runway_computed is not None:
            # If we calculated the true mathematical hard runway from cash and net burn, do not flag as missing
            continue
        if rec[field] is None:
            flags.append(_flag("MISSING", sev, f"{LABELS[field]} not stated", field))

    if nb_stated is not None and (gross is not None and mrr is not None):
        diff = abs(nb_stated - (gross - mrr))
        tol = min(BURN_REL_TOL * abs(gross - mrr), BURN_ABS_TOL)
        if diff > tol:
            flags.append(_flag(
                "BURN_MISMATCH", "HIGH",
                f"stated net burn {nb_stated:,} vs computed {(gross - mrr):,} "
                f"(gross burn - MRR)", "net_burn_stated"))

    if rw_stated is not None and runway_computed is not None:
        if abs(rw_stated - runway_computed) > RUNWAY_TOL_MONTHS:
            flags.append(_flag(
                "RUNWAY_MISMATCH", "HIGH",
                f"stated runway {rw_stated} mo vs computed {runway_computed:.2f} mo",
                "runway_stated"))

    if net_burn_computed is not None and net_burn_computed <= 0:
        flags.append(_flag("CASHFLOW_POSITIVE", "INFO",
                           "MRR covers gross burn (computed net burn <= 0)"))

    if (runway_computed is not None and runway_computed < 6) or cash is None:
        triage = "CRITICAL"
    elif any(f["code"] in ("MISSING", "BURN_MISMATCH", "RUNWAY_MISMATCH") for f in flags):
        triage = "NEEDS_MONITORING"
    else:
        triage = "HEALTHY"

    return {
        "record": rec,
        "net_burn_computed": net_burn_computed,
        "runway_computed": None if runway_computed is None else round(runway_computed, 2),
        "flags": flags,
        "triage": triage,
    }


# ---------------------------------------------------------------- portfolio

# Sort order of importance: Critical / Action Required first, then Needs Monitoring, then Healthy at the end
TRIAGE_ORDER = {"CRITICAL": 0, "NEEDS_MONITORING": 1, "HEALTHY": 2}


def _health_key(a):
    """Sort key, critical / priority first:
    1. Critical assets first (shortest runway, acute capital cliffs),
    2. Needs monitoring (discrepancies and omissions),
    3. Healthy / on-track companies at the end (longest runway / self-sustaining).
    """
    positive = a["net_burn_computed"] is not None and a["net_burn_computed"] <= 0
    runway = a["runway_computed"]
    if runway is None:
        runway = a["record"]["runway_stated"]
    problems = sum(f["severity"] != "INFO" for f in a["flags"])
    tier = TRIAGE_ORDER[a["triage"]]

    if a["triage"] == "CRITICAL":
        # Shortest runway first, most problems first
        return (tier, runway is None, runway or 0, -problems, (a["record"]["company"] or "").lower())
    elif a["triage"] == "NEEDS_MONITORING":
        return (tier, runway is None, runway or 0, -problems, (a["record"]["company"] or "").lower())
    else:
        # Healthy: self-sustaining first, longest runway first
        return (tier, not positive, -(runway or 0), (a["record"]["company"] or "").lower())


def aggregate(records):
    """Portfolio summary. 'ranking' lists input positions from best to worst.

    Totals are plain sums of the stated figures: the model returns no currency,
    so nothing is converted.
    """
    results = [analyze(r) for r in records]
    ranking = sorted(range(len(results)), key=lambda i: _health_key(results[i]))

    def total(values):
        known = [v for v in values if v is not None]
        return {"sum": sum(known) if known else None, "count": len(known)}

    totals = {k: total(a["record"][k] for a in results) for k in ("arr", "mrr", "cash")}
    # Only companies that are burning cash; profits do not offset other burn.
    totals["net_burn"] = total(
        a["net_burn_computed"] if (a["net_burn_computed"] or 0) > 0 else None
        for a in results)

    runways = sorted(a["runway_computed"] for a in results if a["runway_computed"] is not None)
    median = None
    if runways:
        mid = len(runways) // 2
        median = runways[mid] if len(runways) % 2 else (runways[mid - 1] + runways[mid]) / 2

    flag_counts = {}
    for a in results:
        for f in a["flags"]:
            name = f["code"] + (f": {f['field']}" if f["code"] == "MISSING" else "")
            flag_counts[name] = flag_counts.get(name, 0) + 1

    names = [a["record"]["company"].lower() for a in results if a["record"]["company"]]
    return {
        "count": len(results),
        "triage_counts": {t: sum(a["triage"] == t for a in results) for t in TRIAGE_ORDER},
        "totals": totals,
        "median_runway": {"value": median, "count": len(runways)},
        "flag_counts": flag_counts,
        "duplicates": sorted({a["record"]["company"] for a in results
                              if a["record"]["company"]
                              and names.count(a["record"]["company"].lower()) > 1}),
        "ranking": ranking,
        "results": results,
    }


# ---------------------------------------------------------------- outputs

def draft_email(record):
    """Generate an institutional GP inquiry to a portfolio company founder."""
    rec = normalize(record)
    co = rec["company"] or "Portfolio Company"
    missing = [k for k in NUMBER_FIELDS if rec[k] is None]
    analysis = analyze(rec)
    discrepancies = [f for f in analysis["flags"] if f["code"] in ("BURN_MISMATCH", "RUNWAY_MISMATCH")]

    lines = [
        f"Hi {co} Team,",
        "",
        "Thank you for sharing your latest quarterly update. We appreciate the transparency and the continued operational execution across the business.",
        "",
        "As part of our standard quarterly fiduciary review and preparation for our upcoming LP reporting cycle, our investment team is reconciling key capital metrics across the portfolio."
    ]

    requests = []
    if missing:
        field_labels = {
            "cash": "current cash in the bank (excluding pending grants or uncommitted credit facilities)",
            "arr": "Contracted ARR (Annual Recurring Revenue)",
            "mrr": "Latest Monthly Recurring Revenue (MRR) for quarter-end",
            "gross_burn": "Average monthly gross operational expenditures",
            "net_burn_stated": "Monthly net cash burn",
            "runway_stated": "Stated operational runway in months",
        }
        requests.append("Could you kindly confirm the following figures as of the most recent month-end?")
        for k in missing:
            requests.append(f"  • {field_labels.get(k, LABELS[k].capitalize())}")

    if discrepancies:
        requests.append("")
        requests.append("Additionally, a quick clarification on runway and cash burn modeling:")
        for d in discrepancies:
            if d["code"] == "RUNWAY_MISMATCH":
                rw_stated = rec.get("runway_stated")
                rw_calc = analysis.get("runway_computed")
                requests.append(
                    f"  • Reported runway was noted as {rw_stated} months, while calculated cash runway "
                    f"based on current net burn implies ~{rw_calc:.1f} months. Does your stated figure include "
                    "anticipated grant disbursements or pipeline financing?")
            elif d["code"] == "BURN_MISMATCH":
                nb_stated = rec.get("net_burn_stated")
                nb_calc = analysis.get("net_burn_computed")
                requests.append(
                    f"  • Stated net burn (${nb_stated:,.0f}) differs from gross spend minus MRR (${nb_calc:,.0f}). "
                    "Is this driven by working capital adjustments or non-recurring expenditures?")

    if requests:
        lines.append("")
        lines.extend(requests)
        lines.append("")
        lines.append(
            "Having these verified figures will allow us to accurately represent your performance to our advisory "
            "committee and ensure we are proactively aligned on any co-investment or syndicate bridge needs.")
    else:
        lines.append("")
        lines.append("All core figures have been reconciled with our models, and your reporting is in full compliance with our institutional LP audit standards.")

    lines.append("")
    lines.append("Please let us know how we can be helpful with customer introductions or syndicate introductions.")
    lines.append("")
    lines.append("Best regards,")
    lines.append("The Investment & Portfolio Team")
    lines.append("RC Berlin Ventures")
    return "\n".join(lines)


def fmt(v):
    if v is None:
        return "-"
    if isinstance(v, float) and not v.is_integer():
        return f"{v:,.2f}"
    return f"{int(v):,}"
