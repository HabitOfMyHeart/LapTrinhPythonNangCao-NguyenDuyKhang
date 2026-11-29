"""Download pinned MIT-licensed assets once; runtime works offline."""

import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

folder = Path(__file__).resolve().parents[1] / "app/static/vendor"
folder.mkdir(parents=True, exist_ok=True)
assets = {
    "bootstrap.min.css": "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css",
    "bootstrap.LICENSE": "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/LICENSE",
    "chart.umd.js": "https://cdn.jsdelivr.net/npm/chart.js@4.4.8/dist/chart.umd.js",
    "chart.LICENSE": "https://cdn.jsdelivr.net/npm/chart.js@4.4.8/LICENSE.md",
}
manifest = {}
for name, url in assets.items():
    with urlopen(url, timeout=60) as response:
        data = response.read()
    (folder / name).write_bytes(data)
    manifest[name] = {"url": url, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
(folder / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print("Vendored Bootstrap 5.3.3 and Chart.js 4.4.8 with licenses.")
