"""Headless Chrome CDP: genuine responsive screenshots and authenticated dashboard."""

import base64
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import requests
import websocket

ROOT = Path(__file__).resolve().parents[1]
BASE = os.getenv("TEST_BASE_URL", "http://127.0.0.1:5000").rstrip("/")
PROFILE = ROOT / f".local/chrome-cdp-{os.getpid()}"
OUT = ROOT / "docs/report/screenshots"


def main():
    PROFILE.mkdir(parents=True, exist_ok=True)
    active = PROFILE / "DevToolsActivePort"
    active.unlink(missing_ok=True)
    process = subprocess.Popen(
        [
            "C:/Program Files/Google/Chrome/Application/chrome.exe",
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-renderer-backgrounding",
            "--disable-backgrounding-occluded-windows",
            "--run-all-compositor-stages-before-draw",
            "--remote-debugging-port=0",
            f"--user-data-dir={PROFILE}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(100):
            if active.exists():
                break
            time.sleep(0.1)
        port = active.read_text().splitlines()[0]
        tabs = requests.get(f"http://127.0.0.1:{port}/json", timeout=5).json()
        # Chrome may expose extension/service-worker targets first; drive a real page only.
        pages = [
            tab
            for tab in tabs
            if tab.get("type") == "page" and not tab.get("url", "").startswith("chrome-extension://")
        ]
        if not pages:
            raise RuntimeError("No page target found for screenshot capture.")
        ws = websocket.create_connection(
            pages[0]["webSocketDebuggerUrl"], timeout=30, suppress_origin=True
        )
        counter = 0

        def cdp(method, params=None):
            nonlocal counter
            counter += 1
            ws.send(json.dumps({"id": counter, "method": method, "params": params or {}}))
            while True:
                result = json.loads(ws.recv())
                if result.get("id") == counter:
                    if "error" in result:
                        raise RuntimeError(result["error"])
                    return result.get("result", {})

        def evaluate(expression):
            return cdp("Runtime.evaluate", {"expression": expression, "returnByValue": True})[
                "result"
            ].get("value")

        cdp("Page.enable")
        cdp("Page.bringToFront")
        cdp("Network.enable")
        checks = []

        def capture(filename, path, width, height):
            cdp(
                "Emulation.setDeviceMetricsOverride",
                {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": width < 600},
            )
            if path is not None:
                cdp("Page.navigate", {"url": BASE + path})
            for _ in range(100):
                if evaluate("document.readyState") == "complete":
                    break
                time.sleep(0.1)
            time.sleep(0.5)
            metrics = evaluate(
                '({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,title:document.title,chart:!!document.querySelector("#status-chart")})'
            )
            assert metrics["scrollWidth"] <= metrics["width"], metrics
            image = cdp(
                "Page.captureScreenshot",
                {
                    "format": "png",
                    "captureBeyondViewport": True,
                    "fromSurface": True,
                    "clip": {"x": 0, "y": 0, "width": width, "height": height, "scale": 1},
                },
            )
            import io

            from PIL import Image

            pixels = base64.b64decode(image["data"])
            colors = Image.open(io.BytesIO(pixels)).convert("RGB").getcolors(1000000)
            assert colors is None or len(colors) > 500, (
                "Browser returned a blank frame, not evidence."
            )
            (OUT / filename).write_bytes(pixels)
            checks.append({"path": path, "screenshot": filename, **metrics})

        capture("06-mobile-home.png", "/", 390, 844)
        capture("07-mobile-resources.png", "/resources", 390, 844)
        session = requests.Session()
        doc = session.get(BASE + "/auth/login", timeout=10).text
        token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', doc).group(1)
        accounts = json.loads((ROOT / ".local/demo_accounts.json").read_text())
        response = session.post(
            BASE + "/auth/login",
            data={
                "username": "admin_demo",
                "password": accounts["admin_demo"],
                "csrf_token": token,
            },
            timeout=10,
        )
        assert response.url.endswith("/dashboard")
        for cookie in session.cookies:
            cdp(
                "Network.setCookie",
                {
                    "name": cookie.name,
                    "value": cookie.value,
                    "url": BASE,
                    "httpOnly": True,
                },
            )
        capture("08-dashboard.png", "/dashboard", 1366, 1680)
        capture("04-upload.png", "/resources/new", 1366, 1340)
        capture("09-ai-assistant.png", "/ai/assistant", 1366, 1180)
        # Submit a real HTML form in offline mode; this is not a fabricated LLM screenshot.
        evaluate(
            "document.querySelector('#question').value='Flask-WTF bảo vệ CSRF như thế nào?';"
            "const p=document.querySelector('#provider');p.value='demo';"
            "p.dispatchEvent(new Event('change'));"
            "document.querySelector('#ai-form').requestSubmit(); true"
        )
        for _ in range(100):
            if evaluate("!!document.querySelector('.ai-sources')"):
                break
            time.sleep(0.1)
        assert evaluate("document.body.textContent.includes('[Chế độ demo – không dùng LLM]')")
        # Scroll conversation so the cited source links are clearly visible in the screenshot.
        evaluate(
            "const c=document.querySelector('#ai-conversation');"
            "if(c){c.style.maxHeight='none'; c.style.overflow='visible';} true"
        )
        time.sleep(0.3)
        capture("10-ai-demo-citations.png", None, 1366, 1620)
        capture("11-ai-mobile.png", "/ai/assistant", 390, 844)
        (ROOT / "docs/evidence/browser.json").write_text(
            json.dumps(checks, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(json.dumps(checks, ensure_ascii=False, indent=2))
        ws.close()
    finally:
        process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
        shutil.rmtree(PROFILE, ignore_errors=True)


if __name__ == "__main__":
    main()
