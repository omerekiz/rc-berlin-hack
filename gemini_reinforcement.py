"""Gemini weak-point report and reinforcement-case generator.

Architecture role:
    Second stage after gemini_case_judge.py. Reads the saved per-case judgments,
    collects every issue Gemini found (field verdicts, hallucinations, failed
    checks), and makes one structured Gemini call that:
      1. groups the issues into named weak points of the fine-tuned Qwen3.5-4B, and
      2. writes new founder updates with the CORRECT extraction for each weak point,
         to be added to the training seed set before the next distil training run.

Outputs:
    gemini_reinforcement_report.json  - shown on the dashboard
    reinforcement_cases.jsonl          - same {"messages": [user, assistant]} format
                                         as input/train.jsonl, ready to append

Use cases:
    - `python3 gemini_reinforcement.py` from the CLI
    - dashboard button "Build weak-point report"
"""

import json
import logging
import time
from typing import List

from pydantic import BaseModel, Field

from gemini_case_judge import JUDGMENTS_PATH, PREDICTIONS_PATH, read_judgments
from gemini_evaluator import GEMINI_MODEL, _log_gemini_call, get_gemini_api_key

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("gemini_reinforcement")

REPORT_PATH = "gemini_reinforcement_report.json"
CASES_PATH = "reinforcement_cases.jsonl"
GOOD_VERDICTS = ("correct", "correctly_missing")
HEALTH_TIERS = ["TIER_1_OUTPERFORMER", "EFFICIENT_GROWTH", "NEEDS_MONITORING",
                "CRITICAL_RUNWAY_ALERT", "CRITICAL_CAPITAL_CLIFF"]

SYSTEM_INSTRUCTION = """You are the ML lead for a VC fund-reporting extraction model (fine-tuned Qwen3.5-4B).
You receive the issues an auditor found when grading the model on test cases.
1. Group them into weak points. Each weak point is a general, reusable failure pattern
   (e.g. "revenue stated only as monthly revenue is not mapped to MRR/ARR"), not a one-off.
   Cite the case numbers as evidence. Do not invent weak points that the issues do not support.
2. For EACH weak point write exactly 2 new training cases. Each case is a realistic founder update
   (different company, sector, tone and numbers from the test cases) that triggers that weak point,
   plus the fully correct extraction. The extraction MUST follow the reference schema exactly:
   the same keys, nesting, enum values and conventions as the reference extraction. Return it as a
   JSON string in `correct_extraction_json`. Every number in it must follow from the update.
   `health_triage` must be exactly one of: TIER_1_OUTPERFORMER, EFFICIENT_GROWTH, NEEDS_MONITORING,
   CRITICAL_RUNWAY_ALERT, CRITICAL_CAPITAL_CLIFF. No other value is allowed.
3. `teaching_point` says in one sentence what the case teaches the model."""


class WeakPoint(BaseModel):
    title: str = Field(description="Short name, max 8 words")
    description: str = Field(description="One or two sentences: the failure pattern")
    evidence_cases: List[int] = Field(description="1-based case numbers")
    impact: str = Field(description="One sentence: why it matters in an LP report")


class ReinforcementCase(BaseModel):
    weak_point_title: str
    founder_update: str
    correct_extraction_json: str
    teaching_point: str


class ReinforcementPlan(BaseModel):
    headline: str = Field(description="One sentence summary of the model's quality and its weak points")
    weak_points: List[WeakPoint]
    reinforcement_cases: List[ReinforcementCase]


def collect_issues(judgments: dict) -> List[dict]:
    """Flatten every non-passing finding from the saved judgments."""
    issues = []
    for c in judgments.get("cases", []):
        if c.get("status") != "ok":
            continue
        case_no = c["index"] + 1
        for v in c["field_verdicts"]:
            if v["verdict"] not in GOOD_VERDICTS:
                issues.append({"case": case_no, "company": c["company"], "kind": v["verdict"],
                               "field": v["field"], "detail": v["note"]})
        for h in c["hallucinations"]:
            issues.append({"case": case_no, "company": c["company"], "kind": "hallucination", "detail": h})
        for key, label in (("missing_data_handled", "missing data not flagged"),
                           ("highlights_lowlights_ok", "highlights/lowlights problem"),
                           ("health_triage_ok", "health triage problem")):
            if not c[key]:
                issues.append({"case": case_no, "company": c["company"], "kind": label, "detail": c["summary"]})
    return issues


def _reference_example(path: str = PREDICTIONS_PATH) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return json.loads(f.readline())["completion"]["content"]


def _schema_ok(extraction: dict, reference: dict) -> bool:
    """Same top-level and financial_metrics keys as the reference, and a valid health tier."""
    return set(extraction) == set(reference) and \
        set(extraction.get("financial_metrics", {})) == set(reference["financial_metrics"]) and \
        extraction.get("health_triage") in HEALTH_TIERS


def build_report() -> dict:
    """Run the Gemini weak-point call, validate cases, save report + training JSONL."""
    judgments = read_judgments()
    if not judgments.get("cases"):
        return {"error": "No judgments yet. Run the per-case Gemini judge first."}
    api_key = get_gemini_api_key()
    if not api_key:
        return {"error": "GEMINI_API_KEY is not set (environment or .env)."}

    from google import genai
    from google.genai import types

    issues = collect_issues(judgments)
    ok_cases = [c for c in judgments["cases"] if c.get("status") == "ok"]
    stats = {
        "cases_judged": len(ok_cases),
        "fields_checked": sum(len(c["field_verdicts"]) for c in ok_cases),
        "issues_found": len(issues),
        "cases_with_issues": len({i["case"] for i in issues}),
        # cases distil's judge scored as perfect where Gemini still found a problem
        "missed_by_distil_judge": sorted({i["case"] for i in issues
                                          for c in ok_cases
                                          if c["index"] + 1 == i["case"] and (c.get("distil_judge") or 0) >= 1.0}),
        "mean_gemini_score": judgments.get("mean_gemini_score"),
        "mean_distil_judge": judgments.get("mean_distil_judge"),
    }
    base = {"model": GEMINI_MODEL, "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "source_judgments": JUDGMENTS_PATH, "stats": stats, "issues": issues}

    if not issues:
        base.update({"headline": "Gemini found no issues in the judged cases.", "weak_points": [],
                     "reinforcement_cases": []})
        with open(REPORT_PATH, "w", encoding="utf-8") as f:
            json.dump(base, f, indent=2)
        return base

    reference = _reference_example()
    contents = (f"AUDITOR ISSUES (JSON):\n{json.dumps(issues, indent=2)}\n\n"
                f"REFERENCE EXTRACTION (schema and conventions to copy exactly):\n{reference}")
    entry = {"model": GEMINI_MODEL, "task": "weak-point report + reinforcement cases",
             "prompt_chars": len(SYSTEM_INSTRUCTION) + len(contents)}
    started = time.monotonic()
    logger.info("Building weak-point report from %d issues with %s", len(issues), GEMINI_MODEL)
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=ReinforcementPlan,
                temperature=0.4,
            ),
        )
        plan = response.parsed if isinstance(response.parsed, ReinforcementPlan) \
            else ReinforcementPlan.model_validate_json(response.text)
        usage = getattr(response, "usage_metadata", None)
        entry.update({"status": "ok", "latency_ms": round((time.monotonic() - started) * 1000),
                      "input_tokens": getattr(usage, "prompt_token_count", None),
                      "output_tokens": getattr(usage, "candidates_token_count", None),
                      "excerpt": plan.headline[:240]})
        _log_gemini_call(entry)
    except Exception as e:
        logger.exception("Weak-point report failed")
        entry.update({"status": "error", "latency_ms": round((time.monotonic() - started) * 1000),
                      "error": str(e)[:240]})
        _log_gemini_call(entry)
        return {"error": f"Gemini call failed: {e}"}

    ref = json.loads(reference)
    cases, training_rows = [], []
    for rc in plan.reinforcement_cases:
        try:
            extraction = json.loads(rc.correct_extraction_json)
            valid = _schema_ok(extraction, ref)
        except ValueError:
            extraction, valid = None, False
        cases.append({"weak_point_title": rc.weak_point_title, "founder_update": rc.founder_update,
                      "teaching_point": rc.teaching_point, "extraction": extraction, "schema_valid": valid})
        if valid:
            training_rows.append({"messages": [
                {"role": "user", "content": rc.founder_update},
                {"role": "assistant", "content": json.dumps(extraction, ensure_ascii=False)},
            ]})

    with open(CASES_PATH, "w", encoding="utf-8") as f:
        for row in training_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    base.update({"headline": plan.headline,
                 "weak_points": [w.model_dump() for w in plan.weak_points],
                 "reinforcement_cases": cases,
                 "training_file": CASES_PATH,
                 "training_rows_written": len(training_rows)})
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(base, f, indent=2, ensure_ascii=False)
    return base


def read_report() -> dict:
    """Return the last saved weak-point report, or an empty dict."""
    try:
        with open(REPORT_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


if __name__ == "__main__":
    rep = build_report()
    if "error" in rep:
        raise SystemExit(rep["error"])
    print(rep["headline"])
    print(json.dumps(rep["stats"], indent=2))
    for w in rep["weak_points"]:
        print(f"- {w['title']} (cases {w['evidence_cases']}): {w['description']}")
    for c in rep["reinforcement_cases"]:
        print(f"  * [{c['weak_point_title']}] schema_valid={c['schema_valid']} :: {c['teaching_point']}")
    print(f"{rep.get('training_rows_written', 0)} training rows -> {CASES_PATH}")
