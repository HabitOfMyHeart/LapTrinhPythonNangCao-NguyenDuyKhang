"""Capture real local pages with installed Chrome headless (no mock screenshots)."""

import hashlib
import os
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = os.getenv("TEST_BASE_URL", "http://127.0.0.1:5000").rstrip("/")
chrome = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
out = ROOT / "docs/report/screenshots"
profile = ROOT / f".local/chrome-capture-{os.getpid()}"
try:
    for name, url, size in [
        ("01-home.png", "/", "1366,2350"),
        ("02-login.png", "/auth/login", "1366,920"),
        ("03-search-pagination.png", "/resources?tag=python&page=2", "1366,1200"),
        ("05-resource-detail.png", "/resources/1", "1366,1150"),
    ]:
        target = out / name
        # A stale file from an earlier run must never be reported as fresh evidence.
        target.unlink(missing_ok=True)
        subprocess.run(
            [
                str(chrome),
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                "--hide-scrollbars",
                f"--user-data-dir={profile}",
                f"--window-size={size}",
                "--virtual-time-budget=2000",
                f"--screenshot={target}",
                BASE + url,
            ],
            capture_output=True,
            timeout=60,
            check=True,
        )
        for _ in range(50):
            if target.is_file() and target.stat().st_size > 10_000:
                break
            time.sleep(0.2)
        if not target.is_file():
            raise RuntimeError("Screenshot not created: " + name)
        if time.time() - target.stat().st_mtime > 120:
            raise RuntimeError("Screenshot is stale, Chrome did not overwrite it: " + name)
        digest = hashlib.sha256(target.read_bytes()).hexdigest()[:16]
        print(f"{name} {target.stat().st_size} {digest}")
finally:
    shutil.rmtree(profile, ignore_errors=True)
