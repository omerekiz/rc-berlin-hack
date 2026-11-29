# PORTIQ — Investor Reporting AI for VC

Upload founder updates, get a checked metric card for each. From the small
language model the app uses only **extracted** fields; all arithmetic, flags and triage are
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

### Run with the fine-tuned Qwen model

The app is built for the fine-tuned **Qwen3.5-4B** adapter. The adapter weights
(`adapter_model.safetensors`) are **not in this repository**: get the model
package from the team and unpack it outside the repository. Then start vLLM (on a
Mac this needs vllm-metal; the first run downloads the base model):

```sh
vllm serve Qwen/Qwen3.5-4B --revision 851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a \
  --served-model-name base --enable-lora \
  --lora-modules model=/path/to/model-adapter --max-lora-rank 64 \
  --max-model-len 8192 --api-key EMPTY --host 127.0.0.1 --port 8001 \
  --enable-auto-tool-choice --tool-call-parser qwen3_xml --reasoning-parser qwen3
```

In `.env` (copy it from `.env.example`):

```sh
DISTIL_BASE_URL=http://127.0.0.1:8001/v1
DISTIL_API_KEY=EMPTY
DISTIL_ENDPOINT=model
MOCK=0
```

Then run `python app.py`.

- The instructions sent to the model are read from `job_description.json` and
  must match what the adapter was trained with.
- From Qwen's reply the app keeps the company, figures, highlights, lowlights and
  asks. It ignores the model's flags, health label and summary: Python decides.
- A "stated" net burn is dropped if that number is not written in the update,
  because the model sometimes calculates it. This check covers net burn only, so
  review the other figures.
- If a model call fails, the report is listed as failed. No substitute is shown.
- `MODEL_CONCURRENCY` (default 2) limits simultaneous requests. A reply took
  roughly 25 to 40 seconds on an Apple Silicon laptop in testing.
- `PORT` changes the app port (default 5050).

**Mock mode** returns the matching answer when the text is exactly a `test.jsonl`
sample, and the answer from a *random* row for any other text. It is for UI work
only.

## Several updates at once

Drop in several text files. The app makes one model call per file and shows a
portfolio view. **Add Updates** reopens the upload area; new companies are added,
and a newer upload for the same company replaces the earlier one.

Ranking, best to worst: triage (Healthy, Needs monitoring, Critical), then
cash-flow positive first, then longest runway (computed, else stated, else
unknown last), then fewer flags. Totals add figures as stated with **no currency
conversion**; net burn sums only companies that are burning cash. Failed
extractions are listed but not ranked or totalled.

## ClickHouse quarter comparison (optional)

The app saves **automatically** after each audit and each finished number edit
(renames are not saved): company names, figures and triage, not the update text.
The page compares **total ARR in the latest saved quarter with the quarter
before**. Python reads the quarter from the update (such as "Q2 2026"); an update
without one clear quarter is not saved to history. The newest save per company and
quarter wins. The page says how many companies each total covers and warns when
the two quarters do not cover the same ones. Mock-mode rows are kept apart.
Made-up sample updates are in `demo_reports/`.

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
