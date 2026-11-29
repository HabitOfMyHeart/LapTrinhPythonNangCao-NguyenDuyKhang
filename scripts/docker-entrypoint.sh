#!/bin/sh
set -e

python -X utf8 - <<'PY'
import os
import socket
import sys
import time
from urllib.parse import urlparse

url = os.environ.get("DATABASE_URL", "")
parsed = urlparse(url)
host = parsed.hostname
port = parsed.port or 3306
if not host:
    sys.exit("DATABASE_URL must specify a database host.")

deadline = time.monotonic() + int(os.environ.get("DB_WAIT_SECONDS", "60"))
while True:
    try:
        with socket.create_connection((host, port), timeout=2):
            break
    except OSError as exc:
        if time.monotonic() >= deadline:
            sys.exit(f"Database {host}:{port} not reachable: {exc}")
        time.sleep(1)
PY

python -X utf8 -m flask --app wsgi db upgrade

if [ "${SEED_DEMO:-0}" = "1" ]; then
    python -X utf8 -m flask --app wsgi seed-demo
    python -X utf8 -m flask --app wsgi ai index-resources
fi

exec python -X utf8 -m waitress --listen=0.0.0.0:5000 wsgi:app
