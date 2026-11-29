"""Keep company figures in ClickHouse (local or Cloud). Run `python history.py` to test.

The founder update text is never sent. Every save keeps a new row; the dashboard
query lets a company's newest row replace its older one.
"""
import os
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
    source          LowCardinality(String)
) ENGINE = MergeTree ORDER BY (source, saved_at, company_key)
"""
COLUMNS = ["saved_at", "company", "company_key", "arr", "mrr", "cash",
           "net_burn", "runway_computed", "triage", "source"]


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
        # 1 ms apart, so the graph has one ordered point per company.
        rows.append([now + timedelta(milliseconds=len(rows)), r["company"], key,
                     r["arr"], r["mrr"], r["cash"], a["net_burn_computed"],
                     a["runway_computed"], a["triage"], source])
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
        # If running locally without ClickHouse, just return None so the app stays alive
        if local:
            return None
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


# A company's newer row replaces its older ARR; saves that change nothing are hidden.
ARR_POINTS = f"""
SELECT company, change,
       sum(change) OVER (ORDER BY saved_at, company_key
                         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS total
FROM (
    SELECT saved_at, company, company_key,
           ifNull(arr, 0) - lagInFrame(ifNull(arr, 0), 1, toFloat64(0)) OVER (
               PARTITION BY company_key ORDER BY saved_at
               ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS change
    FROM {TABLE}
    WHERE source = {{source:String}}
)
WHERE change != 0
ORDER BY saved_at, company_key
"""
COVERAGE = f"""
SELECT count(arr), count() FROM (
    SELECT company_key, arr FROM {TABLE} WHERE source = {{source:String}}
    ORDER BY saved_at DESC LIMIT 1 BY company_key)
"""


def arr_history(source):
    client = connect()
    if client is None:
        return {"target": target(), "points": [], "with_arr": 0, "companies": 0}
    client.command(SCHEMA)
    points = [{"company": c, "change": d, "total": t} for c, d, t in
              client.query(ARR_POINTS, parameters={"source": source}).result_rows]
    with_arr, companies = client.query(COVERAGE, parameters={"source": source}).result_rows[0]
    return {"target": target(), "points": points,
            "with_arr": with_arr, "companies": companies}


def save(records, source):
    rows, skipped = build_rows(records, source)
    if rows:
        client = connect()
        if client is None:
            return len(rows), skipped
        client.command(SCHEMA)
        client.insert(TABLE, rows, column_names=COLUMNS)
    return len(rows), skipped


if __name__ == "__main__":
    import app  # noqa: F401  (loads .env)
    try:
        client = connect()
        client.command(SCHEMA)
        print(f"Connected to {target()} ClickHouse. Table '{TABLE}' is ready "
              f"({client.command(f'SELECT count() FROM {TABLE}')} rows).")
    except Exception as e:
        raise SystemExit("Connection failed. " + safe_error(e))
