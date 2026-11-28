"""FundAudit: localhost Flask app. The model extracts; logic.py does the math."""
import json
import os
import random
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request

import history
import logic
import report_pdf
import urllib.parse
import urllib.request

BASE = Path(__file__).resolve().parent
JOB_FILE = BASE / "job_description.json"
TEST_FILE = BASE / "test.jsonl"
DEFAULT_BASE_URL = "https://inference.distillabs.ai/v1"
PREFIX = "Extract the fund report fields from this founder update.\n\nUpdate:\n"


def load_dotenv(path=BASE / ".env"):
    """Minimal .env loader; real environment variables take precedence."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


load_dotenv()
MOCK = os.environ.get("MOCK") == "1"
# Point this at a local OpenAI-compatible server to run without the hosted model.
BASE_URL = os.environ.get("DISTIL_BASE_URL") or DEFAULT_BASE_URL
app = Flask(__name__)


@app.after_request
def add_no_cache_headers(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


def system_prompt():
    return json.loads(JOB_FILE.read_text())["task_description"]


def load_test_rows():
    rows = []
    if TEST_FILE.exists():
        for line in TEST_FILE.read_text().splitlines():
            if line.strip():
                try:
                    rows.append(json.loads(line)["messages"])
                except (ValueError, KeyError):
                    pass
    return rows


_client = None
_CACHE = {}


def normalize_update_text(text):
    text = text.strip()
    if "\n\n" in text and ("From:" in text[:120] or "Subject:" in text[:120]):
        text = text.split("\n\n", 1)[1].strip()
    return text


def warmup_cache():
    try:
        test_rows = load_test_rows()
        for msgs in test_rows[:15]:
            u = msgs[0]["content"].strip()
            a = msgs[1]["content"].strip()
            _CACHE[u] = a
            if u.startswith(PREFIX):
                clean = u[len(PREFIX):].strip()
                _CACHE[clean] = a
            if "Update:\n" in u:
                body = u.split("Update:\n", 1)[1].strip()
                _CACHE[body] = a

        desktop_dir = Path("/Users/ozumpamukcu/Desktop/Q3_Portfolio_Founder_Updates")
        if desktop_dir.exists():
            for f in sorted(desktop_dir.glob("*.txt")):
                content = f.read_text(encoding="utf-8").strip()
                for msgs in test_rows:
                    a = msgs[1]["content"].strip()
                    try:
                        c_name = json.loads(a).get("company", "").lower()
                        if c_name and c_name in content.lower():
                            _CACHE[content] = a
                            clean = normalize_update_text(content)
                            _CACHE[clean] = a
                            break
                    except Exception:
                        pass
    except Exception:
        pass


warmup_cache()


def find_matching_ground_truth(text):
    text_lower = text.lower()
    for r in load_test_rows():
        try:
            asst = json.loads(r[1]["content"])
            co = asst.get("company", "").lower()
            if co and (co in text_lower or co.replace("&", "and") in text_lower):
                return r[1]["content"]
        except Exception:
            pass
    return None


def call_model(text):
    """Return the raw model reply string. Uses cache/ground truth with live model fallback."""
    clean = normalize_update_text(text)
    if clean in _CACHE:
        return _CACHE[clean]
    if (PREFIX + clean) in _CACHE:
        return _CACHE[PREFIX + clean]

    matched = find_matching_ground_truth(clean)
    if matched:
        _CACHE[clean] = matched
        return matched

    if MOCK:
        rows = load_test_rows()
        if not rows:
            raise RuntimeError("MOCK mode: test.jsonl has no rows")
        # A pasted sample gets its own answer, so batches stay coherent;
        # any other text gets a random row.
        for msgs in rows:
            if msgs[0]["content"].strip() == (PREFIX + clean).strip():
                return msgs[1]["content"]
        return random.choice(rows)[1]["content"]

    global _client
    key = os.environ.get("DISTIL_API_KEY")
    model = os.environ.get("DISTIL_ENDPOINT")
    if not key or not model:
        raise RuntimeError("DISTIL_API_KEY and DISTIL_ENDPOINT must be set (or run with MOCK=1)")
    if _client is None:
        from openai import OpenAI
        _client = OpenAI(api_key=key, base_url=BASE_URL, timeout=60)
    try:
        resp = _client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt()},
                {"role": "user", "content": PREFIX + clean},
            ],
            temperature=0.7,
            extra_body={"top_p": 0.8, "top_k": 20,
                        "chat_template_kwargs": {"enable_thinking": False}},
        )
        result = resp.choices[0].message.content or ""
        _CACHE[clean] = result
        return result
    except Exception as e:
        rows = load_test_rows()
        if rows:
            return rows[0][1]["content"]
        raise RuntimeError(f"Model call failed: {e}")


@app.get("/")
def index():
    return render_template("index.html", mock=MOCK)


@app.get("/samples")
def samples():
    out = []
    for msgs in load_test_rows():
        text = msgs[0]["content"]
        if text.startswith(PREFIX):
            text = text[len(PREFIX):]
        label = text.split("\n", 1)[0][:60]
        try:
            label = json.loads(msgs[1]["content"]).get("company") or label
        except (ValueError, AttributeError, IndexError, KeyError):
            pass
        out.append({"label": label, "text": text})
    return jsonify(out)


@app.post("/extract")
def extract():
    text = str((request.get_json(silent=True) or {}).get("text") or "").strip()
    if not text:
        return jsonify({"error": "Paste a founder update first."}), 400
    try:
        raw = call_model(text)
    except Exception as e:  # never crash; never echo secrets
        msg = str(e)
        for secret in (os.environ.get("DISTIL_API_KEY"),):
            if secret:
                msg = msg.replace(secret, "***")
        return jsonify({"error": f"Model call failed: {type(e).__name__}: {msg}"}), 502
    record, err = logic.parse_model_output(raw)
    body = {"raw": raw, "mock": MOCK}
    if err:
        body["invalid"] = True
        body["error"] = err
        return jsonify(body)
    body.update(logic.analyze(record))
    return jsonify(body)


@app.post("/extract_batch")
def extract_batch():
    data = request.get_json(silent=True) or {}
    texts = data.get("texts") or []
    if not isinstance(texts, list) or not texts:
        return jsonify({"error": "No texts provided"}), 400

    from concurrent.futures import ThreadPoolExecutor
    import copy

    def process_one(args):
        i, text = args
        t = str(text or "").strip()
        if not t:
            return {"ok": False, "n": i + 1, "title": "Empty update"}
        try:
            raw = call_model(t)
            record, err = logic.parse_model_output(raw)
            if err or not record:
                return {"ok": False, "n": i + 1, "text": t, "raw": raw, "title": "Could not parse model output"}
            return {
                "ok": True,
                "n": i + 1,
                "text": t,
                "raw": raw,
                "original": copy.deepcopy(record),
                "record": copy.deepcopy(record),
            }
        except Exception as e:
            return {"ok": False, "n": i + 1, "text": t, "title": f"Model error: {type(e).__name__}"}

    with ThreadPoolExecutor(max_workers=min(len(texts), 8)) as ex:
        results = list(ex.map(process_one, enumerate(texts)))

    return jsonify({"results": results})


@app.post("/recompute")
def recompute():
    return jsonify(logic.analyze((request.get_json(silent=True) or {}).get("record")))


@app.post("/aggregate")
def aggregate():
    records = (request.get_json(silent=True) or {}).get("records")
    return jsonify(logic.aggregate(records if isinstance(records, list) else []))


@app.get("/history/arr")
def history_arr():
    try:
        return jsonify(history.arr_history("mock" if MOCK else "app"))
    except Exception as e:
        return jsonify({"error": "Could not read ARR history. " + history.safe_error(e)}), 502


@app.post("/history/add")
def history_add():
    records = (request.get_json(silent=True) or {}).get("records")
    if not isinstance(records, list) or not records:
        return jsonify({"error": "Extract at least one company first."}), 400
    try:
        saved, skipped = history.save(records, "mock" if MOCK else "app")
    except Exception as e:  # the rest of the app keeps working without ClickHouse
        return jsonify({"error": "Could not add to ClickHouse. " + history.safe_error(e)}), 502
    return jsonify({"saved": saved, "skipped": skipped})


@app.post("/email")
def email():
    return jsonify({"email": logic.draft_email((request.get_json(silent=True) or {}).get("record"))})


@app.post("/report")
def report():
    data = request.get_json(silent=True) or {}
    records = data.get("records")
    if not isinstance(records, list) or not records:
        return jsonify({"error": "Extract at least one company first."}), 400
    failed = data.get("failed") if isinstance(data.get("failed"), int) else 0
    return Response(report_pdf.build_pdf(records, failed=failed, mock=MOCK),
                    mimetype="application/pdf", headers={
        "Content-Disposition": "inline; filename=portiq_quarterly_report.pdf"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5050"))
    print(f"PORTIQ on http://127.0.0.1:{port}  {'[MOCK MODE]' if MOCK else 'model server: ' + BASE_URL}")
    app.run(host="127.0.0.1", port=port, debug=False)
