"""Exercise dashboard CSV/PNG exports over real HTTP with demo accounts.

Evidence is produced by the running Flask app, not by calling render functions.
"""

import csv
import hashlib
import io
import json
import re
from pathlib import Path

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:5000"
OUT = ROOT / "docs/evidence/report-exports"


def login(username, password):
    session = requests.Session()
    page = session.get(BASE + "/auth/login", timeout=10)
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.text).group(1)
    response = session.post(
        BASE + "/auth/login",
        data={"username": username, "password": password, "csrf_token": token},
        timeout=10,
    )
    response.raise_for_status()
    assert response.url.endswith("/dashboard"), response.url
    return session


def read_csv(content):
    assert content.startswith(b"\xef\xbb\xbf")
    return list(csv.reader(io.StringIO(content.decode("utf-8-sig"))))


def fetch(session, kind):
    response = session.get(BASE + f"/dashboard/report.{kind}", timeout=30)
    response.raise_for_status()
    assert "attachment" in response.headers["Content-Disposition"]
    assert response.headers["Cache-Control"] == "no-store"
    return response.content


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    accounts = json.loads((ROOT / ".local/demo_accounts.json").read_text(encoding="utf-8"))
    anonymous = requests.get(BASE + "/dashboard/report.csv", timeout=10, allow_redirects=False)
    evidence = {
        "base": BASE,
        "anonymous_csv": {"status": anonymous.status_code, "location": anonymous.headers.get("Location")},
    }
    sessions = {}
    for username in ("student_demo", "admin_demo"):
        session = login(username, accounts[username])
        sessions[username] = session
        for kind in ("csv", "png"):
            content = fetch(session, kind)
            path = OUT / f"{username}.{kind}"
            path.write_bytes(content)
            evidence[f"{username}_{kind}"] = {
                "bytes": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
            }
    student_csv = read_csv((OUT / "student_demo.csv").read_bytes())
    admin_csv = read_csv((OUT / "admin_demo.csv").read_bytes())
    evidence["student_rows"] = len(student_csv)
    evidence["admin_rows"] = len(admin_csv)
    evidence["student_scope"] = next(row for row in student_csv if row[:2] == ["Thông tin", "Phạm vi"])[2]
    evidence["admin_scope"] = next(row for row in admin_csv if row[:2] == ["Thông tin", "Phạm vi"])[2]
    with Image.open(OUT / "admin_demo.png") as image:
        evidence["png"] = {
            "format": image.format,
            "size": list(image.size),
            "software": image.info.get("Software"),
            "colors": len(image.convert("RGB").getcolors(1000000) or []),
        }
    (ROOT / "docs/evidence/report-exports.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(evidence, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
