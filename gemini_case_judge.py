"""Per-case Gemini judge for FundAudit extractions.

Architecture role:
    Sends Gemini one test case at a time (founder update + ground truth +
    fine-tuned Qwen3.5-4B output) and asks for a structured verdict: one
    judgement per financial field, plus hallucination, missing-data and
    highlight/lowlight checks and an overall 0-1 score. Results are saved to
    gemini_case_judgments.json and shown on the evaluation dashboard next to
    distil labs' own per-case LLM-judge score, so the two judges can be compared.

Use cases:
    - `python3 gemini_case_judge.py 5` judges the first 5 cases from the CLI.
    - dashboard.py calls run_case_judging() from the "Judge cases with Gemini" button.

Input:
    The distil labs predictions file for the deployed Qwen job (04caeaa7), whose
    rows hold `prompt`, `completion` (ground truth), `prediction` (tuned model)
    and distil's per-case metrics.
"""

import json
import logging
import sys
import time
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from gemini_evaluator import GEMINI_MODEL, _log_gemini_call, get_gemini_api_key

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("gemini_case_judge")

PREDICTIONS_PATH = "04caeaa7-92f2-4180-87a8-dc2818b1a5b6-slm-predictions.jsonl"
JUDGMENTS_PATH = "gemini_case_judgments.json"
MODEL_UNDER_TEST = "Fine-tuned Qwen3.5-4B (distil job 04caeaa7)"

FIELDS = ["arr", "mrr", "gross_burn_monthly", "net_burn_monthly", "cash_in_bank", "runway_months"]

SYSTEM_INSTRUCTION = """You are a meticulous VC fund-reporting auditor. You grade one model extraction at a time.
You receive a founder update, the ground-truth extraction, and the model's extraction (both JSON).
Judge the MODEL against the founder update first and the ground truth second: if the ground truth itself
is wrong according to the update, say so in `notes` and do not penalise the model for matching the update.

Per financial field, choose exactly one verdict:
- correct: value matches what the update states (small rounding such as 61666 vs 61667 is correct)
- correctly_missing: the update does not state it and the model left it null / is_missing=true
- wrong_value: the update states it, the model gives a different number
- hallucinated: the update does not state it, but the model invented a number
- missed: the update states it, but the model left it null

`hallucinations` lists invented facts anywhere in the output (numbers, names, customers, events).
`overall_score` is 0.0-1.0 for how safe this extraction is to put in an LP report as-is."""


class FieldVerdict(BaseModel):
    field: Literal["arr", "mrr", "gross_burn_monthly", "net_burn_monthly", "cash_in_bank", "runway_months"]
    verdict: Literal["correct", "correctly_missing", "wrong_value", "hallucinated", "missed"]
    note: str = Field(description="One short sentence; empty if correct")


class CaseJudgment(BaseModel):
    field_verdicts: List[FieldVerdict]
    hallucinations: List[str]
    missing_data_handled: bool = Field(description="Missing metrics flagged instead of invented")
    highlights_lowlights_ok: bool = Field(description="No bad news spun as a highlight, nothing material omitted")
    health_triage_ok: bool = Field(description="health_triage is a defensible tier given the numbers")
    overall_score: float = Field(ge=0.0, le=1.0)
    summary: str = Field(description="Two sentences max: what is right and what is wrong")


def load_cases(path: str = PREDICTIONS_PATH, limit: int = 5) -> List[dict]:
    """Load the first `limit` cases from a distil predictions JSONL file."""
    cases = []
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i >= limit:
                break
            row = json.loads(line)
            update = row["prompt"][-1]["content"]
            if "Update:\n" in update:
                update = update.split("Update:\n", 1)[1]
            cases.append({
                "index": i,
                "update": update,
                "ground_truth": row["completion"]["content"],
                "prediction": row["prediction"]["content"],
                "distil_judge": row.get("llm-as-a-judge"),
                "distil_rouge": row.get("rouge"),
            })
    return cases


def _company(raw: str) -> Optional[str]:
    try:
        return json.loads(raw).get("company_name")
    except (ValueError, AttributeError):
        return None


def judge_case(client, case: dict) -> dict:
    """Ask Gemini for a structured verdict on one case. Returns a JSON-serialisable dict."""
    from google.genai import types

    contents = (
        f"FOUNDER UPDATE:\n{case['update']}\n\n"
        f"GROUND TRUTH EXTRACTION:\n{case['ground_truth']}\n\n"
        f"MODEL EXTRACTION ({MODEL_UNDER_TEST}):\n{case['prediction']}"
    )
    logger.info("Judging case %s with %s", case["index"], GEMINI_MODEL)
    entry = {"model": GEMINI_MODEL, "task": f"per-case judge, case {case['index'] + 1}",
             "prompt_chars": len(SYSTEM_INSTRUCTION) + len(contents)}
    started = time.monotonic()
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=CaseJudgment,
                temperature=0,
            ),
        )
        judgment = response.parsed if isinstance(response.parsed, CaseJudgment) \
            else CaseJudgment.model_validate_json(response.text)
        usage = getattr(response, "usage_metadata", None)
        entry.update({
            "status": "ok",
            "latency_ms": round((time.monotonic() - started) * 1000),
            "input_tokens": getattr(usage, "prompt_token_count", None),
            "output_tokens": getattr(usage, "candidates_token_count", None),
            "excerpt": f"score {judgment.overall_score:.2f}: {judgment.summary}"[:240],
        })
        _log_gemini_call(entry)
        result = judgment.model_dump()
        result["status"] = "ok"
    except Exception as e:
        logger.exception("Gemini judge failed on case %s", case["index"])
        entry.update({"status": "error", "latency_ms": round((time.monotonic() - started) * 1000),
                      "error": str(e)[:240]})
        _log_gemini_call(entry)
        result = {"status": "error", "error": str(e)[:500]}

    result.update({
        "index": case["index"],
        "company": _company(case["prediction"]) or _company(case["ground_truth"]),
        "update_excerpt": case["update"][:220],
        "update": case["update"],
        "prediction": case["prediction"],
        "ground_truth": case["ground_truth"],
        "distil_judge": case["distil_judge"],
        "distil_rouge": case["distil_rouge"],
    })
    return result


def run_case_judging(limit: int = 5, path: str = PREDICTIONS_PATH) -> dict:
    """Judge the first `limit` cases, save them to JUDGMENTS_PATH and return the report."""
    api_key = get_gemini_api_key()
    if not api_key:
        return {"error": "GEMINI_API_KEY is not set (environment or .env)."}
    from google import genai

    client = genai.Client(api_key=api_key)
    results = [judge_case(client, c) for c in load_cases(path, limit)]
    ok = [r for r in results if r["status"] == "ok"]
    report = {
        "model": GEMINI_MODEL,
        "model_under_test": MODEL_UNDER_TEST,
        "source": path,
        "judged_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "cases": results,
        "mean_gemini_score": round(sum(r["overall_score"] for r in ok) / len(ok), 3) if ok else None,
        "mean_distil_judge": round(sum(r["distil_judge"] or 0 for r in results) / len(results), 3) if results else None,
    }
    with open(JUDGMENTS_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report


def read_judgments() -> dict:
    """Return the last saved judging report, or an empty dict."""
    try:
        with open(JUDGMENTS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    out = run_case_judging(n)
    if "error" in out:
        sys.exit(out["error"])
    for c in out["cases"]:
        if c["status"] != "ok":
            print(f"#{c['index'] + 1} {c['company']}: ERROR {c['error']}")
            continue
        bad = [v for v in c["field_verdicts"] if v["verdict"] not in ("correct", "correctly_missing")]
        print(f"#{c['index'] + 1} {c['company']}: gemini {c['overall_score']:.2f} | distil judge {c['distil_judge']} | "
              f"field issues {len(bad)} | hallucinations {len(c['hallucinations'])}")
        print(f"    {c['summary']}")
    print(f"mean gemini score {out['mean_gemini_score']} vs mean distil judge {out['mean_distil_judge']}")
