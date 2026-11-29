"""Build an allowlisted, secret-scanned source ZIP; optionally smoke-test its extraction."""

import argparse
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import uuid
import zipfile
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
ZIP = DIST / "2374802010212_NguyenDuyKhang_TechHubLearning_MaNguon.zip"
TOP_FILES = {
    "README.md",
    "HUONG_DAN_CHAY.md",
    "DESIGN.md",
    "PRODUCT.md",
    "run.bat",
    "setup.bat",
    "requirements.txt",
    "requirements.in",
    "pyproject.toml",
    "config.py",
    "wsgi.py",
    ".env.example",
    ".gitignore",
    "Dockerfile",
    "docker-compose.yml",
    ".dockerignore",
}
FOLDERS = {"app", "migrations", "database", "docs", "scripts", "tests", "vendor"}
SKIP_PARTS = {"__pycache__", ".pytest_cache", ".ruff_cache", ".venv", ".local", "storage"}


def source_files():
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT)
        if relative.parts[0] not in FOLDERS and relative.as_posix() not in TOP_FILES:
            continue
        if any(part in SKIP_PARTS for part in relative.parts):
            continue
        if relative.as_posix().startswith(("docs/reference/", "docs/report/rendered/")):
            continue
        if path.name.startswith("~$") or path.suffix in {".pyc", ".log"} or path.name == ".env":
            continue
        yield path, relative.as_posix()


def local_secrets():
    env = dotenv_values(ROOT / ".env")
    values = [
        env.get("SECRET_KEY"),
        env.get("OPENROUTER_API_KEY"),
        env.get("GEMINI_API_KEY"),
        env.get("MAIL_PASSWORD"),
    ]
    for name in ["DATABASE_URL", "TEST_DATABASE_URL"]:
        if env.get(name):
            values.append(make_url(env[name]).password)
    for name in ["mysql.json", "demo_accounts.json"]:
        path = ROOT / ".local" / name
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            values.extend(v for v in data.values() if isinstance(v, str) and len(v) >= 12)
    return [value.encode("utf-8") for value in values if value and len(value) >= 12]


def build():
    DIST.mkdir(exist_ok=True)
    forbidden = local_secrets()
    manifest = {}
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=7) as archive:
        for path, name in sorted(source_files(), key=lambda pair: pair[1]):
            content = path.read_bytes()
            if any(secret in content for secret in forbidden) or re.search(rb'sk-or-v1-[a-fA-F0-9]{64}', content):
                raise RuntimeError(
                    "Local secret found in release file (value not printed): " + name
                )
            if path.suffix == ".docx":
                with zipfile.ZipFile(path) as document:
                    if any(
                        secret in document.read(item)
                        for item in document.namelist()
                        for secret in forbidden
                    ):
                        raise RuntimeError("Local secret found inside DOCX: " + name)
            manifest[name] = {"bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
            archive.writestr("TECHHUB_LEARNING/" + name, content)
        archive.writestr("TECHHUB_LEARNING/source-manifest.json", json.dumps(manifest, indent=2))
    with zipfile.ZipFile(ZIP) as archive:
        assert archive.testzip() is None
        assert all(
            not any(part in SKIP_PARTS for part in Path(name).parts) for name in archive.namelist()
        )
        assert not any(Path(name).name == ".env" for name in archive.namelist())
    return manifest


SMOKE_CODE = r"""
import json, re
from pathlib import Path
from app import create_app
from app.extensions import db
from flask_migrate import upgrade

app = create_app()
with app.app_context():
    assert db.engine.url.database == 'techhub_test', 'Refuse to clear non-test database'
    upgrade(directory='migrations')
    # The pytest suite deliberately leaves its final fixture in this dedicated DB.
    # Start release smoke from empty data, never from the runtime database.
    for table in reversed(db.metadata.sorted_tables):
        db.session.execute(table.delete())
    db.session.commit()
    runner = app.test_cli_runner()
    first = runner.invoke(args=['seed-demo'])
    assert first.exit_code == 0, first.output
    before = {t.name: db.session.scalar(db.select(db.func.count()).select_from(t)) for t in db.metadata.sorted_tables}
    second = runner.invoke(args=['seed-demo'])
    assert second.exit_code == 0, second.output
    after = {t.name: db.session.scalar(db.select(db.func.count()).select_from(t)) for t in db.metadata.sorted_tables}
    assert before == after, (before, after)
# Each HTTP request needs its own app context, as in the real WSGI server.
# Keeping the CLI app context above alive would retain g.csrf_token across login's session.clear().
client = app.test_client()
for path in ['/', '/resources', '/resources?page=2', '/posts', '/api/v1/health']:
    assert client.get(path).status_code == 200, path
assert client.get('/api/v1/health').json['data']['database'] == 'mysql'
assert client.get('/api/v1/resources').json['meta']['total'] == 12
page = client.get('/auth/login').get_data(as_text=True)
csrf = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page).group(1)
accounts = json.loads(Path('.local/demo_accounts.json').read_text())
response = client.post('/auth/login', data={'username':'student_demo', 'password':accounts['student_demo'], 'csrf_token':csrf})
assert response.status_code == 302
assert client.get('/dashboard').status_code == 200
csv_export = client.get('/dashboard/report.csv')
assert csv_export.status_code == 200 and csv_export.data.startswith(b'\xef\xbb\xbf')
assert 'Học liệu của tôi'.encode('utf-8') in csv_export.data
png_export = client.get('/dashboard/report.png')
assert png_export.status_code == 200 and png_export.data.startswith(b'\x89PNG\r\n\x1a\n')
ai_page = client.get('/ai/assistant').get_data(as_text=True)
ai_csrf = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', ai_page).group(1)
ai_response = client.post('/ai/assistant',data={'question':'Flask-WTF bảo vệ CSRF như thế nào?', 'provider':'demo','csrf_token':ai_csrf})
assert ai_response.status_code == 200, ai_response.status_code
assert '[Chế độ demo – không dùng LLM]' in ai_response.get_data(as_text=True)
print(json.dumps({'status':'PASS', 'runtime_database':'mysql', 'testing_flag':app.testing,
                  'seed_idempotent':before == after, 'public_resources':12,
                  'csrf_login_dashboard':'PASS', 'report_csv_png':'PASS',
                  'ai_demo_citations':'PASS',
                  'dependencies':'existing verified venv, clean extracted source'}))
"""


def smoke():
    env = dotenv_values(ROOT / ".env")
    uri = env.get("TEST_DATABASE_URL")
    if not uri or make_url(uri).database != "techhub_test":
        raise RuntimeError("Smoke test requires the separate techhub_test database.")
    scratch = ROOT / ".local" / ("release-smoke-" + uuid.uuid4().hex)
    scratch.mkdir(parents=True)
    with zipfile.ZipFile(ZIP) as archive:
        archive.extractall(scratch)
    project = scratch / "TECHHUB_LEARNING"
    (project / ".env").write_text(
        f"SECRET_KEY={secrets.token_hex(32)}\nDATABASE_URL={uri}\nMAIL_BACKEND=console\nLLM_PROVIDER=demo\n",
        encoding="utf-8",
    )
    # Do not inherit a runtime connection string from the calling shell.
    process_env = {
        key: value
        for key, value in os.environ.items()
        if key
        not in {
            "DATABASE_URL",
            "SECRET_KEY",
            "UPLOAD_FOLDER",
            "FLASK_APP",
            "PYTHONPATH",
            "OPENROUTER_API_KEY",
            "LLM_PROVIDER",
        }
    }
    process_env["PYTHONUTF8"] = "1"
    run = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", SMOKE_CODE],
        cwd=project,
        env=process_env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    if run.returncode:
        raise RuntimeError("Extracted release smoke failed:\n" + run.stdout + run.stderr)
    result = json.loads(run.stdout.strip().splitlines()[-1])
    (ROOT / "docs/evidence/package-smoke.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    print("Extracted release smoke: PASS (MySQL test DB only).")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    manifest = build()
    if args.smoke:
        smoke()
        manifest = build()  # Include smoke evidence in the final ZIP.
    result = {
        "zip": ZIP.name,
        "files": len(manifest),
        "bytes": ZIP.stat().st_size,
        "sha256": hashlib.sha256(ZIP.read_bytes()).hexdigest(),
        "archive_crc": "PASS",
        "local_secret_scan": "PASS",
        "excluded": [".env", ".venv", ".local", "storage", "cache", "reference", "rendered pages"],
    }
    (DIST / "RELEASE_VALIDATION.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
