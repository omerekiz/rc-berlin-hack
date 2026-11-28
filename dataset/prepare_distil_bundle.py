#!/usr/bin/env python3
"""
Prepare the official Distil Labs bundle (config.yaml, job_description.json, train.jsonl, test.jsonl)
formatted strictly according to Distil Labs specification for question-answering tasks.
"""

import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BUNDLE_DIR = os.path.join(BASE_DIR, "distil_bundle")
os.makedirs(BUNDLE_DIR, exist_ok=True)

# 1. Config YAML
config_text = """base:
  task: question-answering
  student_model_name: Qwen3.5-0.8B
  teacher_model_name: zai.glm-5.3-low-thinking
  llm_num_parallel_requests: 16
evaluation:
  llm_as_a_judge_model_name: zai.glm-5.3-low-thinking
synthgen:
  output_is_json: true
"""

config_path = os.path.join(BUNDLE_DIR, "config.yaml")
with open(config_path, "w", encoding="utf-8") as f:
    f.write(config_text)
print(f"Created config: {config_path}")

# 2. Job Description JSON
task_desc = (
    "You are FundAudit, an institutional venture capital portfolio intelligence model.\n"
    "Your task is to analyze informal, unstructured portfolio company monthly and quarterly updates and extract an audit-grade institutional report.\n\n"
    "You must:\n"
    "1. Extract core financial metrics: ARR, MRR, Gross Burn, Net Burn, Cash Balance, and Runway Months (with currency and is_missing flags).\n"
    "2. Flag missing critical metrics (e.g. if Cash in Bank, Net Burn, or Revenue are omitted, set 'is_missing': true and add to missing_data_flags).\n"
    "3. Detect founder spin or runway discrepancies (e.g. if the founder claims 10 months of runway but hard cash divided by net burn is 5.0 months because they included uncommitted grants or pending debt, flag 'FOUNDER_RUNWAY_SPIN' in audit_discrepancies).\n"
    "4. Disentangle authentic Highlights vs. Lowlights (isolate bad news buried inside optimistic prose).\n"
    "5. Extract actionable Founder Asks (categorized as CAPITAL, INTRODUCTIONS, TALENT, LEGAL, or ADVISORY with an assigned actionee).\n"
    "6. Triage the company into health quadrants: TIER_1_OUTPERFORMER, EFFICIENT_GROWTH, NEEDS_MONITORING, or CRITICAL_CAPITAL_CLIFF.\n"
    "7. Generate a crisp, standardized 2-sentence institutional summary suitable for the quarterly LP investor report.\n\n"
    "Output MUST strictly be valid JSON adhering to the specified schema with no markdown ticks or chat preamble."
)

judge_instructions = (
    "Score 1 if the assistant response is valid JSON, accurately extracts ARR, MRR, Net Burn, and Cash Balance, "
    "correctly flags any missing metrics with 'is_missing': true, detects founder runway discrepancies when present, "
    "and cleanly categorizes highlights, lowlights, and founder asks without hallucination. Otherwise score 0."
)

synthgen_instructions = (
    "Generate realistic, varied startup investor updates across B2B SaaS, Hardware, DeepTech, FinTech, and BioTech. "
    "Vary the tone from concise bullets to informal, messy founder emails with typos and narrative spin. "
    "In approximately 35% of examples, intentionally omit either cash balance or monthly burn rate to test missing metric detection. "
    "In approximately 25% of examples, introduce founder runway spin (claiming longer runway based on future grants or debt) to test reconciliation."
)

job_desc_data = {
    "task_description": task_desc,
    "llm_as_a_judge_instructions": judge_instructions,
    "synthetic_data_generation_instructions": synthgen_instructions
}

job_desc_path = os.path.join(BUNDLE_DIR, "job_description.json")
with open(job_desc_path, "w", encoding="utf-8") as f:
    json.dump(job_desc_data, f, indent=2, ensure_ascii=False)
print(f"Created job description: {job_desc_path}")

# 3. Convert master_dataset into train.jsonl and test.jsonl in QA messages format
master_path = os.path.join(BASE_DIR, "master_dataset.json")
with open(master_path, "r", encoding="utf-8") as f:
    examples = json.load(f)

train_rows = [ex for ex in examples if ex["split"] == "train"]
test_rows = [ex for ex in examples if ex["split"] == "test"]

train_jsonl_path = os.path.join(BUNDLE_DIR, "train.jsonl")
with open(train_jsonl_path, "w", encoding="utf-8") as f:
    for ex in train_rows:
        row = {
            "messages": [
                {"role": "user", "content": ex["input"]},
                {"role": "assistant", "content": json.dumps(ex["output"], ensure_ascii=False)}
            ]
        }
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
print(f"Created train.jsonl ({len(train_rows)} rows): {train_jsonl_path}")

test_jsonl_path = os.path.join(BUNDLE_DIR, "test.jsonl")
with open(test_jsonl_path, "w", encoding="utf-8") as f:
    for ex in test_rows:
        row = {
            "messages": [
                {"role": "user", "content": ex["input"]},
                {"role": "assistant", "content": json.dumps(ex["output"], ensure_ascii=False)}
            ]
        }
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
print(f"Created test.jsonl ({len(test_rows)} rows): {test_jsonl_path}")
print("Distil bundle preparation complete!")
