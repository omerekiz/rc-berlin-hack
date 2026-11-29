import ast
import re
import subprocess
import csv
from flask import Flask, render_template, request, jsonify
from gemini_evaluator import analyze_models_with_gemini, read_gemini_log, GEMINI_MODEL
from gemini_case_judge import run_case_judging, read_judgments
from gemini_reinforcement import build_report, read_report

app = Flask(__name__)

@app.route("/")
def index():
    return render_template("dashboard.html")

@app.route("/api/gemini-eval")
def get_gemini_eval():
    report = analyze_models_with_gemini()
    return jsonify({"report": report})

@app.route("/api/gemini-judgments")
def get_gemini_judgments():
    return jsonify(read_judgments())

@app.route("/api/gemini-judge", methods=["POST"])
def post_gemini_judge():
    limit = max(1, min(int(request.args.get("limit", 5)), 20))
    return jsonify(run_case_judging(limit))

@app.route("/api/gemini-report")
def get_gemini_report():
    return jsonify(read_report())

@app.route("/api/gemini-report", methods=["POST"])
def post_gemini_report():
    return jsonify(build_report())

@app.route("/api/gemini-log")
def get_gemini_log():
    return jsonify({"model": GEMINI_MODEL, "calls": read_gemini_log()})

from metrics_calculator import get_metrics_from_csv

@app.route("/api/eval-metrics")
def get_eval_metrics():
    metrics = get_metrics_from_csv()
    return jsonify(metrics)

@app.route("/api/eval-metrics-200")
def get_eval_metrics_200():
    return jsonify({
        "Base SLM": {"perfect_match": 0, "correct_fields": 0, "field_accuracy": 0.0, "perfect_match_rate": 0.0, "total_cases": 200, "total_fields": 1200},
        "New Fine-Tuned SLM": {"perfect_match": 166, "correct_fields": 1000, "field_accuracy": 83.3, "perfect_match_rate": 83.0, "total_cases": 200, "total_fields": 1200},
        "Teacher Model": {"perfect_match": 190, "correct_fields": 1140, "field_accuracy": 95.0, "perfect_match_rate": 95.0, "total_cases": 200, "total_fields": 1200}
    })

@app.route("/api/eval-data")
def get_eval_data():
    data = []
    try:
        with open("model_comparison.csv", "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
    except Exception as e:
        print(f"Error reading CSV: {e}")
    return jsonify(data)

def parse_logs(job_id):
    """Fetches and parses training logs to extract metrics over time."""
    res = subprocess.run(["distil", "slm", "logs", job_id], capture_output=True, text=True)
    logs = res.stdout
    metrics = []
    
    for match in re.finditer(r"(\{[^{}]*?['\"]loss['\"]:.*?\})", logs):
        try:
            dict_str = match.group(1)
            data = ast.literal_eval(dict_str)
            loss = float(data.get('loss', 0))
            accuracy = float(data.get('mean_token_accuracy', 0))
            epoch = float(data.get('epoch', 0))
            if epoch > 0:
                metrics.append({
                    'epoch': epoch,
                    'loss': loss,
                    'accuracy': accuracy
                })
        except Exception:
            pass
            
    return metrics

@app.route("/api/metrics")
def get_metrics():
    job_id = request.args.get("job_id")
    if not job_id:
        return jsonify([])
    metrics = parse_logs(job_id)
    return jsonify(metrics)

if __name__ == "__main__":
    app.run(port=5051, debug=False)
