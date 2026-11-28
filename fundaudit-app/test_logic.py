from report_pdf import build_pdf
from logic import aggregate, analyze, parse_model_output, draft_email

NULLS = {"company": None, "arr": None, "mrr": None, "gross_burn": None,
         "net_burn_stated": None, "cash": None, "runway_stated": None,
         "highlights": [], "lowlights": [], "asks": []}


def rec(**kw):
    return {**NULLS, **kw}


def codes(result):
    return [f["code"] for f in result["flags"]]


def test_a_short_runway_mismatch():
    r = analyze(rec(arr=1000000, gross_burn=80000, mrr=15000, cash=260000, runway_stated=10))
    assert r["net_burn_computed"] == 65000
    assert r["runway_computed"] == 4.0
    assert "RUNWAY_MISMATCH" in codes(r)
    assert r["triage"] == "CRITICAL"


def test_b_burn_mismatch_and_cashflow_positive():
    r = analyze(rec(gross_burn=110000, mrr=120000, net_burn_stated=15000))
    assert r["net_burn_computed"] == -10000
    assert r["runway_computed"] is None
    assert "BURN_MISMATCH" in codes(r)
    assert "CASHFLOW_POSITIVE" in codes(r)


def test_c_all_nulls():
    r = analyze(NULLS)
    missing = [f for f in r["flags"] if f["code"] == "MISSING"]
    assert len(missing) == 3
    assert {(f["field"], f["severity"]) for f in missing} == {
        ("cash", "CRITICAL"), ("runway_stated", "HIGH"), ("arr", "MEDIUM")}
    assert r["triage"] == "CRITICAL"
    assert r["net_burn_computed"] is None and r["runway_computed"] is None


def test_healthy_consistent_numbers():
    r = analyze(rec(arr=3400000, mrr=290000, gross_burn=340000, net_burn_stated=50000,
                    cash=900000, runway_stated=18))
    assert r["net_burn_computed"] == 50000
    assert r["runway_computed"] == 18.0
    assert r["flags"] == []
    assert r["triage"] == "HEALTHY"


def test_burn_tolerance_either_threshold_flags():
    def flagged(gross, mrr, stated):
        return "BURN_MISMATCH" in codes(analyze(rec(
            mrr=mrr, gross_burn=gross, net_burn_stated=stated)))
    # computed 50000: 2000 is the tighter limit
    assert not flagged(340000, 290000, 52000)
    assert flagged(340000, 290000, 52001)
    # computed 5000: 10% (500) is the tighter limit
    assert not flagged(15000, 10000, 5500)
    assert flagged(15000, 10000, 5501)


def test_thresholds_use_unrounded_runway():
    r = analyze(rec(arr=1, gross_burn=20000, mrr=10000, cash=59960, runway_stated=6))
    assert r["runway_computed"] == 6.0  # display value
    assert r["triage"] == "CRITICAL"    # real value is 5.996


def test_non_finite_numbers_become_null():
    r, _ = parse_model_output('{"arr": Infinity, "cash": NaN, "mrr": "inf"}')
    assert r["arr"] is None and r["cash"] is None and r["mrr"] is None
    assert build_pdf([r]).startswith(b"%PDF")


def test_runway_tolerance_boundary():
    r = analyze(rec(arr=1, gross_burn=20000, mrr=10000, cash=100000, runway_stated=11.5))
    assert r["runway_computed"] == 10.0
    assert "RUNWAY_MISMATCH" not in codes(r)
    r = analyze(rec(arr=1, gross_burn=20000, mrr=10000, cash=100000, runway_stated=11.6))
    assert "RUNWAY_MISMATCH" in codes(r)


def test_needs_monitoring_when_missing_only():
    r = analyze(rec(gross_burn=20000, mrr=10000, cash=100000, runway_stated=10))
    assert codes(r) == ["MISSING"]  # arr
    assert r["triage"] == "NEEDS_MONITORING"


def test_parse_clean_and_wrapped():
    line = '{"company":"X","arr":1,"mrr":null,"gross_burn":null,"net_burn_stated":null,' \
           '"cash":5,"runway_stated":null,"highlights":["a"],"lowlights":[],"asks":[]}'
    r, err = parse_model_output(line)
    assert err is None and r["company"] == "X" and r["cash"] == 5
    r, err = parse_model_output("Sure! Here you go:\n```json\n" + line + "\n```")
    assert err is None and r["highlights"] == ["a"]


def test_parse_invalid_never_raises():
    for bad in ["", "nope", "{broken", "[1,2]", None, "{\"a\": }"]:
        r, err = parse_model_output(bad)
        assert r is None and err


def test_parse_coerces_types():
    r, _ = parse_model_output('{"company":"Y","arr":"1,200,000","cash":"n/a","highlights":"x"}')
    assert r["arr"] == 1200000 and r["cash"] is None and r["highlights"] == ["x"]
    assert r["asks"] == []


def test_email_asks_for_missing_numbers():
    email = draft_email(rec(company="Z"))
    assert "current cash in the bank" in email and "ARR" in email


def test_aggregate_ranking_and_totals():
    good = rec(company="Good", arr=100, mrr=10000, gross_burn=20000, cash=300000, runway_stated=30)
    rich = rec(company="Rich", arr=200, mrr=30000, gross_burn=20000, cash=50000, runway_stated=12)
    ok = rec(company="Ok", arr=300, mrr=10000, gross_burn=20000, cash=120000, runway_stated=12)
    watch = rec(company="Watch", mrr=10000, gross_burn=20000, cash=900000, runway_stated=90)
    bad = rec(company="Bad", mrr=10000, gross_burn=60000, cash=100000, runway_stated=2)
    items = [bad, ok, watch, good, rich]
    p = aggregate(items)
    assert [items[i]["company"] for i in p["ranking"]] == ["Bad", "Watch", "Rich", "Good", "Ok"]
    assert p["triage_counts"] == {"HEALTHY": 3, "NEEDS_MONITORING": 1, "CRITICAL": 1}
    assert p["totals"]["arr"] == {"sum": 600, "count": 3}
    assert p["totals"]["net_burn"] == {"sum": 80000, "count": 4}  # Rich excluded
    assert p["median_runway"] == {"value": 21.0, "count": 4}
    assert p["flag_counts"]["MISSING: arr"] == 2
    assert p["duplicates"] == []


def test_aggregate_empty_unknown_and_duplicates():
    assert aggregate([])["ranking"] == []
    unknown = rec(company="A", arr=1, cash=5, runway_stated=None)
    short = rec(company="a", arr=1, cash=5, runway_stated=3)
    p = aggregate([unknown, short])
    assert p["totals"]["mrr"] == {"sum": None, "count": 0}
    assert p["duplicates"] == ["A", "a"]
    assert p["ranking"] == [0, 1]  # Priority order: needs monitoring / issues first


def test_pdf_empty_and_awkward_text():
    assert build_pdf([]).startswith(b"%PDF")
    record = rec(company="<b>A & B", asks=["x < y " * 80])
    assert build_pdf([record, record], failed=1, mock=True).startswith(b"%PDF")


def test_runway_auto_derived_when_unstated():
    # If founder gives cash and net burn, runway must be computed and NOT flagged as missing
    item = rec(company="AutoRunwayCo", arr=1000000, cash=600000, net_burn_stated=50000, runway_stated=None)
    analysis = analyze(item)
    assert analysis["runway_computed"] == 12.0
    assert not any(f["field"] == "runway_stated" for f in analysis["flags"])


def test_clickhouse_rows():
    from history import COLUMNS, build_rows
    rows, skipped = build_rows(
        [rec(company="  Acme   GmbH ", arr=5, mrr=1, gross_burn=3), rec(arr=9),
         rec(company="acme gmbh")], "mock")
    assert skipped == 1 and len(rows) == 2
    first, second = (dict(zip(COLUMNS, r)) for r in rows)
    assert first["company_key"] == second["company_key"] == "acme gmbh"
    assert first["net_burn"] == 2 and second["arr"] is None
    assert first["saved_at"] < second["saved_at"] and first["source"] == "mock"
