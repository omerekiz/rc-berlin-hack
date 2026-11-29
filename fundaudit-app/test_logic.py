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


def qwen_reply(**metrics):
    import json
    def m(v):
        return {"value": v, "currency": "EUR", "is_missing": v is None}
    return json.dumps({
        "company_name": "Acme", "financial_metrics": {k: m(v) for k, v in metrics.items()},
        "highlights": ["a"], "founder_asks": [{"category": "X", "description": "intro"}],
        "health_triage": "TIER_1_OUTPERFORMER", "lp_report_summary": "ignored"})


def test_qwen_reply_is_flattened_and_python_decides_triage():
    r, err = parse_model_output(qwen_reply(
        arr=1, mrr=15000, gross_burn_monthly=80000, net_burn_monthly=None,
        cash_in_bank=260000, runway_months=10))
    assert err is None and r["company"] == "Acme" and r["asks"] == ["intro"]
    assert r["gross_burn"] == 80000 and r["net_burn_stated"] is None
    assert analyze(r)["triage"] == "CRITICAL"  # not the model's label


def test_unrelated_json_is_invalid():
    for bad in ['{}', '{"answer": 42}', '{"financial_metrics": "none"}']:
        assert parse_model_output(bad)[0] is None


def test_calculated_net_burn_is_not_treated_as_stated():
    from logic import drop_unwritten_net_burn
    def kept(value, text):
        return drop_unwritten_net_burn(rec(net_burn_stated=value), text)["net_burn_stated"]
    assert kept(50000, "revenue EUR 200k, spending EUR 250k") is None
    assert kept(-60000, "net positive cash flow of +$60,000... spend 290k") == -60000
    assert kept(40000, "we burn 40k a month") == 40000
    assert kept(15000, "Netto-Burn 15.000 EUR pro Monat") == 15000
    assert kept(1900000, "Burn 1,9 Mio.") == 1900000
    assert kept(65000, "net burn: $65,000/mo") == 65000


class FakeModel:
    def __init__(self, reply=None):
        self.reply, self.calls = reply, []
        self.chat = self.completions = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.reply is None:
            raise ConnectionError("down")
        from types import SimpleNamespace as N
        return N(choices=[N(message=N(content=self.reply))])


def real_mode(monkeypatch, fake):
    import app
    monkeypatch.setattr(app, "MOCK", False)
    monkeypatch.setattr(app, "_client", fake)
    app._CACHE.clear()
    monkeypatch.setenv("DISTIL_API_KEY", "x")
    monkeypatch.setenv("DISTIL_ENDPOINT", "model")
    return app


def test_model_failure_is_an_error_never_a_sample(monkeypatch):
    app = real_mode(monkeypatch, FakeModel(None))
    client = app.app.test_client()
    text = "Daylight Mobility: ARR $1k, cash $2k."  # a company in the sample data
    response = client.post("/extract", json={"text": text})
    assert response.status_code == 502 and "record" not in response.get_json()
    item = client.post("/extract_batch", json={"texts": [text]}).get_json()["results"][0]
    assert item["ok"] is False and "record" not in item and "raw" not in item


def test_real_mode_calls_model_for_known_company(monkeypatch):
    fake = FakeModel(qwen_reply(arr=1000, cash_in_bank=2000))
    app = real_mode(monkeypatch, fake)
    samples = app.load_test_rows()
    text = samples[0][0]["content"].removeprefix(app.PREFIX)  # an exact sample
    record = app.app.test_client().post("/extract", json={"text": text}).get_json()["record"]
    assert record["arr"] == 1000 and len(fake.calls) == 1
    call = fake.calls[0]
    assert call["messages"][0]["content"] == app.system_prompt()
    assert call["messages"][1]["content"] == text.strip()
    assert (call["temperature"], call["top_p"], call["extra_body"]["top_k"]) == (0.7, 0.8, 20)


def test_clickhouse_without_password_fails_loudly(monkeypatch):
    import pytest
    import history
    monkeypatch.setenv("CLICKHOUSE_TARGET", "local")
    monkeypatch.delenv("CLICKHOUSE_LOCAL_PASSWORD", raising=False)
    for call in (lambda: history.save([rec(company="A")], "app"),
                 lambda: history.arr_history("app")):
        with pytest.raises(RuntimeError, match="not set up"):
            call()


def test_report_quarter_is_read_not_guessed():
    from logic import report_quarter
    assert report_quarter("Demo Alpha - Q2 2026 update\nARR 2M") == "2026-Q2"
    assert report_quarter("Update Date: Q3 / November 2026") == "2026-Q3"
    assert report_quarter("Acme Q3/2026\nup from Q2 2026") == "2026-Q3"
    assert report_quarter("Hello\nQ2 2026 was 1M, Q3 2026 is 2M") == ""
    assert report_quarter("ARR 2M, great Q3") == ""
    assert report_quarter("") == ""


def test_quarter_comparison_totals():
    from history import compare, previous_quarter
    assert previous_quarter("2026-Q1") == "2025-Q4"
    q2 = [("A", "a", "2026-Q2", 100.0), ("B", "b", "2026-Q2", 200.0),
          ("Old", "old", "2026-Q1", 7.0)]
    out = compare(q2 + [("A", "a", "2026-Q3", 150.0)])
    assert (out["previous"], out["current"]) == ("2026-Q2", "2026-Q3")
    assert (out["previous_total"], out["current_total"], out["change"]) == (300, 150, -150)
    assert (out["previous_count"], out["current_count"], out["same_companies"]) == (2, 1, False)
    out = compare(q2 + [("A", "a", "2026-Q3", 150.0), ("B", "b", "2026-Q3", 180.0),
                        ("C", "c", "2026-Q3", None)])
    assert out["same_companies"] and out["change"] == 30 and out["percent"] == 10
    only = compare(q2[:2])
    assert only["previous_total"] is None and only["change"] is None
    assert compare([])["current"] is None
