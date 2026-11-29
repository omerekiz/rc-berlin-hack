# PORTIQ — Investor Reporting AI for VC

Paste a founder's quarterly update, get an audited metric card. A hosted small
language model only **extracts** fields; all arithmetic, flags and triage are
deterministic Python (`logic.py`).

## Run

Needs Python 3.9+. Installing dependencies needs internet once.

```sh
cd fundaudit-app
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

pytest -q                      # tests
MOCK=1 python app.py           # no network; open http://127.0.0.1:5050
```

Against the real model:

```sh
cp .env.example .env           # set DISTIL_API_KEY and DISTIL_ENDPOINT (model name)
python app.py
```

### Against a local model

Serve the base model plus the LoRA adapter with vLLM (run from the folder that
contains `model-adapter/`; on a Mac this needs vllm-metal):

```sh
vllm serve Qwen/Qwen3.5-4B --revision 851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a --served-model-name base --enable-lora \
  --lora-modules model=../Models/latest-model --max-lora-rank 64 \
  --api-key EMPTY --host 127.0.0.1 --enable-auto-tool-choice --tool-call-parser qwen3_xml --reasoning-parser qwen3
```

Then set in `.env`:

```sh
DISTIL_BASE_URL=http://127.0.0.1:8000/v1
DISTIL_API_KEY=EMPTY
DISTIL_ENDPOINT=model
MOCK=0
```

`PORT` changes the port. The only model call goes to
`DISTIL_BASE_URL` (default `https://inference.distillabs.ai/v1`). The system prompt is read from
`job_description.json` on each call.

**Mock mode** returns the matching answer when the text is exactly a `test.jsonl`
sample, and the answer from a *random* row for any other text. It is for UI work
only.

## Several updates at once

Separate updates with a line containing `===`. The app makes one model call per
update, then shows a portfolio view: totals, triage split, flag counts, founder
asks and a ranking. Click a company to open and edit its card; **Expand** makes
the right panel full screen.

Ranking, best to worst: triage (Healthy, Needs monitoring, Critical), then
cash-flow positive first, then longest runway (computed, else stated, else
unknown last), then fewer flags. Totals add figures as stated with **no currency
conversion**; net burn sums only companies that are burning cash. Failed
extractions are listed but not ranked or totalled.

## ClickHouse ARR history (optional)

The app saves **automatically** after each audit and each finished number edit
(renames are not saved): company names, figures and triage, not the update text.
The page draws "Portfolio ARR as reports arrive" from that history. Mock-mode
rows are kept apart.

**Local (data stays on this machine).** Install with `brew install --cask clickhouse`,
give the `default` user a password in your server's users config, listen on
`127.0.0.1` only, and set `CLICKHOUSE_TARGET=local` and
`CLICKHOUSE_LOCAL_PASSWORD` in `.env`. Start it with
`clickhouse server --config-file=/path/to/config.xml`.

**Cloud.** Set `CLICKHOUSE_TARGET=cloud` and the `CLICKHOUSE_HOST`, `_USER` and
`_PASSWORD` values. `dashboard.sql` has queries for a Cloud dashboard.

Test either with `python history.py`.

## Rules

| Item | Rule |
|---|---|
| Computed net burn | `gross_burn - mrr`, when both exist |
| Computed runway | `cash / computed net burn`, when cash exists and burn > 0 |
| `MISSING` | null `cash` (CRITICAL), `runway_stated` (HIGH), `arr` (MEDIUM) |
| `BURN_MISMATCH` | stated vs computed differ by more than 10% of computed or more than 2000 (either one) |
| `RUNWAY_MISMATCH` | stated vs computed differ by more than 1.5 months |
| `CASHFLOW_POSITIVE` | computed net burn <= 0 |
| Triage | `CRITICAL` if computed runway < 6 or cash is null; else `NEEDS_MONITORING` on any mismatch or missing flag; else `HEALTHY` |

## Report

**Quarterly report (PDF)** covers every company currently extracted on screen,
including your edits: portfolio summary, colour-coded ranking, flag counts,
company figures and founder asks. Repeated companies are counted each time, with
a warning. Failed extractions are left out and their number is stated.

Nothing is saved to disk. Refreshing the page or clicking **Extract** again
replaces the on-screen results, so download the report first.

Editing a number calls `/recompute`, so the browser has no second copy of the rules.
The founder email asks for every one of the six numbers that is null.
