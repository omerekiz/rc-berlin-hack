"""Keep company figures in ClickHouse (local or Cloud). Run `python history.py` to test.

The founder update text is never sent. Every save keeps a new row; the dashboard
query lets a company's newest row replace its older one.
"""
import os
import re
from datetime import datetime, timedelta, timezone

import logic

TABLE = "fund_updates"
SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    saved_at        DateTime64(3, 'UTC'),
    company         String,
    company_key     String,
    arr             Nullable(Float64),
    mrr             Nullable(Float64),
    cash            Nullable(Float64),
    net_burn        Nullable(Float64),
    runway_computed Nullable(Float64),
    triage          LowCardinality(String),
    source          LowCardinality(String),
    quarter         String DEFAULT ''
) ENGINE = MergeTree ORDER BY (source, saved_at, company_key)
"""
COLUMNS = ["saved_at", "company", "company_key", "arr", "mrr", "cash",
           "net_burn", "runway_computed", "triage", "source", "quarter"]
QUARTER_FORMAT = re.compile(r"^20\d\d-Q[1-4]$")


def build_rows(records, source, now=None):
    """Return (rows, number skipped). Python recomputes all derived values."""
    now = now or datetime.now(timezone.utc)
    rows, skipped = [], 0
    for record in records:
        a = logic.analyze(record)
        r = a["record"]
        key = " ".join((r["company"] or "").split()).lower()
        if not key:  # without a name, repeat saves could not be de-duplicated
            skipped += 1
            continue
        quarter = str((record or {}).get("quarter") or "")
        if not QUARTER_FORMAT.match(quarter):
            quarter = ""
        # 1 ms apart, so rows from one save keep their order.
        rows.append([now + timedelta(milliseconds=len(rows)), r["company"], key,
                     r["arr"], r["mrr"], r["cash"], a["net_burn_computed"],
                     a["runway_computed"], a["triage"], source, quarter])
    return rows, skipped


def target():
    """'local' (ClickHouse on this machine) or 'cloud'."""
    return "cloud" if os.environ.get("CLICKHOUSE_TARGET", "").lower() == "cloud" else "local"


def connect():
    local = target() == "local"
    names = (("CLICKHOUSE_LOCAL_PASSWORD",) if local else
             ("CLICKHOUSE_HOST", "CLICKHOUSE_USER", "CLICKHOUSE_PASSWORD"))
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        raise RuntimeError("ClickHouse is not set up. Missing in .env: " + ", ".join(missing))
    import clickhouse_connect
    if local:  # the host is fixed, so "local" can never send data elsewhere
        options = dict(host="127.0.0.1", port=8123, secure=False, username="default",
                       password=os.environ["CLICKHOUSE_LOCAL_PASSWORD"])
    else:
        options = dict(host=os.environ["CLICKHOUSE_HOST"], port=8443, secure=True,
                       username=os.environ["CLICKHOUSE_USER"],
                       password=os.environ["CLICKHOUSE_PASSWORD"])
    return clickhouse_connect.get_client(connect_timeout=15, send_receive_timeout=60, **options)


def safe_error(error):
    message = f"{type(error).__name__}: {error}"
    for name in ("CLICKHOUSE_PASSWORD", "CLICKHOUSE_LOCAL_PASSWORD"):
        if os.environ.get(name):
            message = message.replace(os.environ[name], "***")
    return message[:300]


def ensure_table(client):
    client.command(SCHEMA)
    # Tables created before quarters existed get the column; old rows stay "".
    client.command(f"ALTER TABLE {TABLE} ADD COLUMN IF NOT EXISTS quarter String DEFAULT ''")


# The newest saved version of each company in each quarter.
LATEST = f"""
SELECT company, company_key, quarter, arr FROM {TABLE}
WHERE source = {{source:String}} AND quarter != ''
ORDER BY saved_at DESC LIMIT 1 BY company_key, quarter
"""


def previous_quarter(quarter):
    year, q = int(quarter[:4]), int(quarter[-1])
    return f"{year - 1}-Q4" if q == 1 else f"{year}-Q{q - 1}"


def compare(rows):
    """rows: (company, company_key, quarter, arr). Total ARR of the latest saved
    quarter against the quarter before it. Each total adds every company with ARR
    in that quarter; same_companies says whether both cover the same ones."""
    if not rows:
        return {"current": None, "previous": None}
    current = max(r[2] for r in rows)
    previous = previous_quarter(current)

    def total(quarter):
        values = {key: arr for _, key, q, arr in rows if q == quarter and arr is not None}
        return set(values), (sum(values.values()) if values else None)

    before_names, before = total(previous)
    after_names, after = total(current)
    both = before is not None and after is not None
    return {"current": current, "previous": previous,
            "previous_total": before, "current_total": after,
            "previous_count": len(before_names), "current_count": len(after_names),
            "same_companies": before_names == after_names,
            "change": after - before if both else None,
            "percent": (after - before) / before * 100 if both and before else None}


def arr_history(source):
    client = connect()
    ensure_table(client)
    rows = client.query(LATEST, parameters={"source": source}).result_rows
    return {"target": target(), **compare(rows)}


def save(records, source):
    """Return (saved, skipped without a name, skipped without a quarter)."""
    rows, skipped = build_rows(records, source)
    dated = [row for row in rows if row[-1]]
    if records:
        client = connect()  # raises when not set up, even if nothing is saved
        ensure_table(client)
        if dated:
            client.insert(TABLE, dated, column_names=COLUMNS)
    return len(dated), skipped, len(rows) - len(dated)


if __name__ == "__main__":
    import app  # noqa: F401  (loads .env)
    try:
        client = connect()
        ensure_table(client)
        print(f"Connected to {target()} ClickHouse. Table '{TABLE}' is ready "
              f"({client.command(f'SELECT count() FROM {TABLE}')} rows).")
    except Exception as e:
        raise SystemExit("Connection failed. " + safe_error(e))
