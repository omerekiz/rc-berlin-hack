"""Send checked company figures to ClickHouse. Run `python history.py` to test the connection.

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


def connect():
    names = ("CLICKHOUSE_HOST", "CLICKHOUSE_USER", "CLICKHOUSE_PASSWORD")
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        raise RuntimeError("ClickHouse is not set up. Missing in .env: " + ", ".join(missing))
    import clickhouse_connect
    return clickhouse_connect.get_client(
        host=os.environ["CLICKHOUSE_HOST"], username=os.environ["CLICKHOUSE_USER"],
        password=os.environ["CLICKHOUSE_PASSWORD"], port=8443, secure=True,
        connect_timeout=15, send_receive_timeout=60)


def safe_error(error):
    message = f"{type(error).__name__}: {error}"
    password = os.environ.get("CLICKHOUSE_PASSWORD")
    return (message.replace(password, "***") if password else message)[:300]


def save(records, source):
    rows, skipped = build_rows(records, source)
    if rows:
        client = connect()
        client.command(SCHEMA)
        client.insert(TABLE, rows, column_names=COLUMNS)
    return len(rows), skipped


if __name__ == "__main__":
    import app  # noqa: F401  (loads .env)
    try:
        client = connect()
        client.command(SCHEMA)
        print(f"Connected. Table '{TABLE}' is ready "
              f"({client.command(f'SELECT count() FROM {TABLE}')} rows).")
    except Exception as e:
        raise SystemExit("Connection failed. " + safe_error(e))
