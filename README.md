# PORTIQ

**Turns messy founder updates into a checked portfolio overview for VC finance teams.**
Built at Big Berlin Hack 2026.

## The problem

Every quarter, portfolio companies send updates in different formats. Someone has
to copy the numbers by hand, spot what is missing, and check whether the stated
runway matches the figures.

## How it works

```
Founder update → small language model → Python checks → portfolio dashboard
                 (extracts)              (does the math)  + PDF report + quarter comparison
```

1. **Upload** founder updates as text files, one company per file.
2. **Extract:** a fine-tuned Qwen3.5-4B model reads ARR, monthly revenue, burn, cash,
   runway, highlights, lowlights and asks.
3. **Check:** plain Python calculates burn and runway, flags problems and ranks
   the companies using fixed rules.
4. **Act:** review and edit the figures, draft an email to the founder, and
   create a PDF report.

**Runs on a laptop:** in our demo setup, the Qwen model, the app and ClickHouse
all run on one Mac, so reading and saving updates works with Wi-Fi off.

**Example:** a founder says they have 10 months of runway. They spend 80k a month,
earn 15k, and have 260k in the bank. Python calculates `260k / (80k - 15k) = 4`
months and flags the mismatch.

## The rules

| Check | Rule |
|---|---|
| Net burn | Gross burn minus monthly revenue. If either is missing, the stated net burn is used |
| Runway | Cash divided by net burn, when net burn is above zero |
| Missing data | Cash (critical), ARR (medium), and runway (high) if it also cannot be calculated |
| Burn mismatch | Stated and calculated differ by more than 10% or 2,000 |
| Runway mismatch | Stated and calculated differ by more than 1.5 months |
| **Critical** | Calculated runway under 6 months, or cash is missing |
| **Needs monitoring** | Not critical, but has missing data or a mismatch |
| **Healthy** | None of the above |

## Partner technology

| Partner | How we use it |
|---|---|
| **Distil Labs** | Fine-tuning small models to extract the report fields |
| **ClickHouse** | Stores company figures and powers the graph comparing total ARR with the previous quarter. Runs locally or in ClickHouse Cloud |
| **Aikido** | Security scanning of this repository, followed by fixes |
| **Google Gemini** | Audits the fine-tuned model's extractions case by case in the dashboard and writes new training examples for weak points it finds |

### Security scan (Aikido)

- Notified us of a vulnerability in our document operations (using `document.write`-style methods can lead to XSS attacks) — fixed and confirmed solved on rescan.
- A leaked API key was identified during dev setup; we revoked the key and moved credentials to environment variables.

![Aikido dashboard showing the XSS and leaked-key findings both marked Solved](docs/images/aikido-xss-solved.png)

### Model audit (Gemini)

Gemini reviews the fine-tuned model's output case by case against the source update. The dashboard shows input, output and Gemini's verdict side by side for each case. On VoltaGrid, it caught the model missing €10,000 of monthly revenue because the founder never called it "MRR" — and wrote a targeted training example for the next fine-tuning run.

![Per-case Gemini judge: founder update and model extraction side by side, with Gemini's verdict underneath](docs/images/gemini-percase-judge.png)

## Model: base vs. fine-tuned

The app uses **Qwen3.5-4B fine-tuned with Distil Labs**. These are the Distil Labs
evaluation results (`distil slm metrics`). Scores run from 0 to 1; higher is
better.

| Distil metric | Base model | Fine-tuned model |
|---|---|---|
| ROUGE (text overlap with expected answer) | 0.45 | **0.71** |
| Exact match (binary) | 0.00 | 0.00 |
| LLM judge | 0.00 | **0.83** |
| LLM judge, reference-free | 0.00 | **0.83** |

Fine-tuning improved ROUGE and both judge scores. The exact-match score stayed at
zero, and the model still makes mistakes, so a person should check the figures.

Model settings and licenses are in [`Models/`](Models). An earlier, smaller
LFM2.5-350M version is there too. Adapter weight files are not included in that
folder.

## Try it

You need Python 3.9+.

```sh
cd fundaudit-app
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
MOCK=1 PORT=5050 python app.py
```

Open http://127.0.0.1:5050. **Mock mode** needs no model: it shows saved sample
answers, which will usually not match the file you upload. Use it only to try the
interface. Without ClickHouse, the app shows a history error and the rest works.

To run the real Qwen model (needs the adapter weights from our team), set up
ClickHouse or run the tests, see the [app guide](fundaudit-app/README.md).

## Repository

| Folder or file | Contents |
|---|---|
| [`fundaudit-app/`](fundaudit-app) | Web app, rules, PDF report and tests |
| [`Models/`](Models) | Model settings and licenses |
| [`Datasets/`](Datasets), [`input/`](input) | Training and test data |
| `dashboard.py` and evaluation scripts | Model comparison tools |
