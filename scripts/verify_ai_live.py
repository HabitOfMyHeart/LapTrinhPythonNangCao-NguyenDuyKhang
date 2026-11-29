"""One opt-in real OpenRouter request, through the web app with CSRF and consent.

Stores only the demo question, answer, citation metadata and provider model.
Never prints/records API keys, credentials, Bearer tokens or provider error bodies.
"""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]


def main():
    base = "http://127.0.0.1:5000"
    accounts = json.loads((ROOT / ".local/demo_accounts.json").read_text(encoding="utf-8"))
    session = requests.Session()
    page = session.get(base + "/auth/login", timeout=10)
    csrf = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.text).group(1)
    login = session.post(
        base + "/auth/login",
        data={"username": "student_demo", "password": accounts["student_demo"], "csrf_token": csrf},
        timeout=15,
    )
    assert login.status_code == 200 and login.url.endswith("/dashboard")
    question = "Flask-WTF bảo vệ CSRF trong biểu mẫu như thế nào?"
    page = session.get(base + "/ai/assistant", timeout=10)
    assert page.status_code == 200
    csrf = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.text).group(1)
    result = session.post(
        base + "/ai/assistant",
        data={"question": question, "provider": "openrouter", "consent": "y", "csrf_token": csrf},
        timeout=80,
    )
    from html import unescape

    record = {
        "time_utc": datetime.now(timezone.utc).isoformat(),
        "requested_model": "openrouter/free",
        "http_status": result.status_code,
        "transport": "real HTTP + HTML session/CSRF + consent",
        "question": question,
    }
    if result.status_code == 200 and "AI thật · " in result.text:
        model = re.search(r"AI thật · ([^<]+)", result.text).group(1).strip()
        answer = re.search(r'<div class="ai-answer">(.*?)</div>', result.text, re.S).group(1)
        citations = re.findall(r'class="ai-source" href="([^"]+)"', result.text)
        mode = "general" if "kiến thức chung" in result.text else "openrouter"
        record.update(
            status="PASS",
            mode=mode,
            actual_model=unescape(model),
            answer=unescape(answer),
            citation_urls=citations,
        )
        if mode == "openrouter":
            assert citations and re.search(r"\[\d+\]", record["answer"])
        else:
            assert "Ngoài học liệu:" in record["answer"] and not citations
        (ROOT / ".local/ai-live-response.html").write_text(result.text, encoding="utf-8")
    else:
        error = re.search(r'<div class="notice" role="alert">(.*?)</div>', result.text, re.S)
        record.update(
            status="BLOCKED",
            safe_message=unescape(error.group(1))
            if error
            else "Không nhận được câu trả lời có nguồn hợp lệ.",
        )
    (ROOT / "docs/evidence/ai-live.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    # A copy for later authenticated browser screenshots without another provider call.
    if record["status"] == "PASS":
        private = ROOT / ".local/ai-live-answer.json"
        private.write_text(
            json.dumps(
                {"question": question, "answer": record["answer"], "model": record["actual_model"]},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    print(json.dumps(record, ensure_ascii=False, indent=2))
    sys.exit(0 if record["status"] == "PASS" else 2)


if __name__ == "__main__":
    main()
