"""Real HTTP/JSON demonstration. Logs never contain passwords or Bearer tokens."""

import argparse
import io
import json
import re
import sys
import uuid
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    from app.cli import sample_file

    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:5000")
    parser.add_argument("--accounts", type=Path, default=ROOT / ".local/demo_accounts.json")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    accounts = json.loads(args.accounts.read_text(encoding="utf-8"))
    records = []

    def call(method, path, expected, **kwargs):
        response = requests.request(method, base + "/api/v1" + path, timeout=15, **kwargs)
        content = (
            response.json()
            if "application/json" in response.headers.get("Content-Type", "")
            else None
        )
        record = {
            "method": method,
            "path": path,
            "status": response.status_code,
            "expected": expected,
        }
        if content:
            safe = json.loads(json.dumps(content))
            if isinstance(safe.get("data"), dict) and "token" in safe["data"]:
                safe["data"]["token"] = "[REDACTED]"
            record["json"] = safe
        records.append(record)
        assert response.status_code == expected, record
        print(f"{method:6} {path:42} -> {response.status_code}")
        return response

    call("GET", "/health", 200)
    call("GET", "/resources?per_page=2&page=2", 200)
    call("GET", "/me", 401)
    headers = {}
    for username in ["student_demo", "moderator_demo"]:
        token = call(
            "POST", "/auth/tokens", 201, json={"username": username, "password": accounts[username]}
        ).json()["data"]["token"]
        headers[username] = {"Authorization": "Bearer " + token}
    user, moderator = headers.values()
    subject = call("GET", "/subjects", 200).json()["data"][0]["id"]
    category = call("GET", "/categories", 200).json()["data"][0]["id"]
    data = {
        "title": "HTTP demo " + uuid.uuid4().hex[:8],
        "body_source": "Bài viết được tạo bằng requests qua mạng TCP/HTTP.",
        "subject_id": subject,
        "category_id": category,
    }
    post = call("POST", "/posts", 201, headers=user, json=data).json()["data"]["id"]
    call("PATCH", f"/posts/{post}", 200, headers=user, json={"title": data["title"] + " updated"})
    call("POST", "/posts", 400, headers=user, json={"title": "x"})
    call("DELETE", f"/posts/{post}", 204, headers=user)
    file = sample_file(
        "HTTP verification", "Học liệu dùng để kiểm chứng HTTP upload kiểm duyệt download.", "pdf"
    )
    resource = call(
        "POST",
        "/resources",
        201,
        headers=user,
        data={
            "title": "HTTP upload verification",
            "description": "Minh chứng HTTP thật bằng thư viện requests.",
            "subject_id": subject,
            "category_id": category,
            "tags": "http",
        },
        files={"file": ("http-demo.pdf", io.BytesIO(file.read()), "application/pdf")},
    ).json()["data"]["id"]
    call("GET", f"/resources/{resource}", 404)
    call("POST", f"/moderation/{resource}/approve", 403, headers=user, json={})
    call("POST", f"/moderation/{resource}/approve", 200, headers=moderator, json={})
    call("GET", "/resources?q=HTTP&per_page=1", 200)
    response = call("GET", f"/resources/{resource}/download", 200)
    assert response.content.startswith(b"%PDF-")
    call(
        "PATCH",
        f"/resources/{resource}",
        200,
        headers=user,
        json={"title": "HTTP edited requires moderation"},
    )
    call("GET", f"/resources/{resource}/download", 404)
    call("DELETE", f"/resources/{resource}", 204, headers=user)
    for header in headers.values():
        call("DELETE", "/auth/tokens/current", 204, headers=header)
        call("GET", "/me", 401, headers=header)

    # HTML login with real CSRF, useful evidence beyond Flask test_client.
    session = requests.Session()
    html = session.get(base + "/auth/login", timeout=10).text
    csrf = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)
    response = session.post(
        base + "/auth/login",
        data={"csrf_token": csrf, "username": "student_demo", "password": accounts["student_demo"]},
        timeout=10,
    )
    assert response.status_code == 200 and response.url.endswith("/dashboard")
    records.append(
        {
            "method": "POST",
            "path": "/auth/login + dashboard",
            "status": 200,
            "expected": 200,
            "csrf": "verified",
        }
    )
    admin_session = requests.Session()
    html = admin_session.get(base + "/auth/login", timeout=10).text
    csrf = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)
    response = admin_session.post(
        base + "/auth/login",
        data={"csrf_token": csrf, "username": "admin_demo", "password": accounts["admin_demo"]},
        timeout=10,
    )
    assert response.status_code == 200 and response.url.endswith("/dashboard")
    html = admin_session.get(base + "/admin/network", timeout=10).text
    csrf = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)
    response = admin_session.post(base + "/admin/network", data={"csrf_token": csrf}, timeout=10)
    assert response.status_code == 200 and "Kết nối TCP thành công" in response.text
    records.append(
        {
            "method": "POST",
            "path": "/admin/network",
            "status": 200,
            "expected": 200,
            "tcp_mysql": "verified",
        }
    )
    path = ROOT / "docs/evidence/http-client.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"PASS: {len(records)} real HTTP checks. Evidence: docs/evidence/http-client.json")


if __name__ == "__main__":
    main()
