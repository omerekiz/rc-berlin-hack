import os
import csv
import json
import time
from datetime import datetime, timezone
from google import genai
from google.genai import types

GEMINI_MODEL = "gemini-3.5-flash"
GEMINI_LOG_PATH = "gemini_calls.jsonl"


def get_gemini_api_key():
    """GEMINI_API_KEY from the environment, else from the gitignored .env file."""
    key = os.environ.get("GEMINI_API_KEY")
    if key:
        return key
    try:
        with open(".env", "r", encoding="utf-8") as f:
            for line in f:
                name, _, val = line.strip().partition("=")
                if name.strip() == "GEMINI_API_KEY" and val.strip():
                    return val.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    return None


def _log_gemini_call(entry):
    """Append one Gemini call record to GEMINI_LOG_PATH (shown on the dashboard)."""
    entry["timestamp"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        with open(GEMINI_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except OSError as e:
        print(f"Could not write Gemini log: {e}")


def read_gemini_log(limit=20):
    """Return the most recent Gemini call records, newest first."""
    try:
        with open(GEMINI_LOG_PATH, "r", encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
    except FileNotFoundError:
        return []
    return rows[-limit:][::-1]


def analyze_models_with_gemini(csv_path="model_comparison.csv"):
    """
    Reads the model comparison CSV and uses Gemini to analyze the performance
    of the different models as a VC Finance Manager.
    """
    api_key = get_gemini_api_key()
    if not api_key:
        return "Error: GEMINI_API_KEY environment variable not set. Please set it to run the Gemini analysis."
        
    client = genai.Client(api_key=api_key)
    
    # Read the CSV data
    csv_data = ""
    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            csv_data = f.read()
    except FileNotFoundError:
        return "Error: model_comparison.csv not found."

    prompt = f"""
    You are an expert VC Finance Manager and Data Scientist. 
    I am providing you with a CSV containing evaluation results for an institutional portfolio reporting extraction task.
    We are comparing three models:
    1. Ground Truth (Expected Output)
    2. Fine-Tuned SLM (Qwen3.5-4B + LoRA, distilled from a GLM 5.3 teacher)
    3. Base SLM (Qwen3.5-4B, untuned)
    4. Teacher Model (GLM 5.3)

    Please analyze the failures and successes of the Fine-Tuned SLM compared to the Ground Truth. 
    Specifically look for:
    - Hallucinations (making up numbers, names, or metrics)
    - Missing data handling (did it properly output null/is_missing when data wasn't in the prompt?)
    - Categorization (did it confuse highlights and lowlights?)

    Output a clean, concise Markdown report summarizing your findings. Do not include raw JSON in your output, just the analytical insights.

    Here is the CSV data:
    {csv_data}
    """

    entry = {"model": GEMINI_MODEL, "task": "meta-evaluation of model_comparison.csv",
             "prompt_chars": len(prompt)}
    started = time.monotonic()
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )
        usage = getattr(response, "usage_metadata", None)
        entry.update({
            "status": "ok",
            "latency_ms": round((time.monotonic() - started) * 1000),
            "input_tokens": getattr(usage, "prompt_token_count", None),
            "output_tokens": getattr(usage, "candidates_token_count", None),
            "excerpt": (response.text or "")[:240],
        })
        _log_gemini_call(entry)
        return response.text
    except Exception as e:
        entry.update({"status": "error", "latency_ms": round((time.monotonic() - started) * 1000),
                      "error": str(e)[:240]})
        _log_gemini_call(entry)
        return f"Gemini API Error: {str(e)}"

if __name__ == "__main__":
    # Test the function if run directly
    print(analyze_models_with_gemini())
