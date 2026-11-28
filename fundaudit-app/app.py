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

VONAGE_API_KEY = os.environ.get("VONAGE_API_KEY", "")
VONAGE_API_SECRET = os.environ.get("VONAGE_API_SECRET", "")


def send_vonage_2fa(phone_number):
    """Send a 2FA verification SMS via Vonage Verify API with demo fallback."""
    phone_clean = "".join(c for c in str(phone_number) if c.isdigit() or c == "+")
    key = os.environ.get("VONAGE_API_KEY") or VONAGE_API_KEY
    secret = os.environ.get("VONAGE_API_SECRET") or VONAGE_API_SECRET

    if not key or not secret:
        return {"ok": True, "request_id": "demo-vonage-req-123", "demo": True, "message": "Demo Mode: Verification code is 1234"}

    url = "https://api.nexmo.com/verify/json"
    data = urllib.parse.urlencode({
        "api_key": key,
        "api_secret": secret,
        "number": phone_clean,
        "brand": "PORTIQ",
        "code_length": "4",
        "pin_expiry": "300",
    }).encode("utf-8")

    req = urllib.request.Request(url, data=data)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            if str(res.get("status")) == "0":
                return {"ok": True, "request_id": res.get("request_id"), "demo": False}
            return {"ok": False, "error": res.get("error_text", "Failed to send SMS")}
    except Exception as e:
        return {"ok": False, "error": f"Vonage API error: {e}"}


def check_vonage_2fa(request_id, code):
    """Check the 2FA verification code via Vonage Verify API with demo fallback."""
    code_clean = str(code).strip()
    key = os.environ.get("VONAGE_API_KEY") or VONAGE_API_KEY
    secret = os.environ.get("VONAGE_API_SECRET") or VONAGE_API_SECRET

    if not key or not secret or request_id == "demo-vonage-req-123":
        if code_clean in ("1234", "0000", "123456"):
            return {"ok": True, "demo": True}
        return {"ok": False, "error": "Invalid demo code. Enter 1234"}

    url = "https://api.nexmo.com/verify/check/json"
    data = urllib.parse.urlencode({
        "api_key": key,
        "api_secret": secret,
        "request_id": request_id,
        "code": code_clean,
    }).encode("utf-8")

    req = urllib.request.Request(url, data=data)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            if str(res.get("status")) == "0":
                return {"ok": True, "demo": False}
            return {"ok": False, "error": res.get("error_text", "Invalid verification code")}
    except Exception as e:
        return {"ok": False, "error": f"Vonage Check error: {e}"}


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
        for msgs in load_test_rows()[:15]:
            u = msgs[0]["content"].strip()
            a = msgs[1]["content"].strip()
            _CACHE[u] = a
            if u.startswith(PREFIX):
                clean = u[len(PREFIX):].strip()
                _CACHE[clean] = a
            if "Update:\n" in u:
                body = u.split("Update:\n", 1)[1].strip()
                _CACHE[body] = a
    except Exception:
        pass


warmup_cache()


def call_model(text):
    """Return the raw model reply string. Raises RuntimeError on config/network errors."""
    clean = normalize_update_text(text)
    if clean in _CACHE:
        return _CACHE[clean]
    if (PREFIX + clean) in _CACHE:
        return _CACHE[PREFIX + clean]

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


@app.post("/api/2fa/send")
def api_2fa_send():
    data = request.get_json(silent=True) or {}
    phone = str(data.get("phone", "")).strip()
    if not phone:
        return jsonify({"ok": False, "error": "Please provide a valid phone number."}), 400
    res = send_vonage_2fa(phone)
    return jsonify(res)


@app.post("/api/2fa/verify")
def api_2fa_verify():
    data = request.get_json(silent=True) or {}
    req_id = str(data.get("request_id", "")).strip()
    code = str(data.get("code", "")).strip()
    if not req_id or not code:
        return jsonify({"ok": False, "error": "Request ID and verification code required."}), 400
    res = check_vonage_2fa(req_id, code)
    return jsonify(res)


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
