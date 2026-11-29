"""Manage a project-owned MySQL 8 instance; never change the installed service."""

import argparse
import glob
import json
import os
import secrets
import shutil
import socket
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
DATA = LOCAL / "mysql-data"
PORT = 13307


def find_mysql_bin():
    env_bin = os.getenv("MYSQL_BIN")
    if env_bin:
        return Path(env_bin)
    candidates = [
        Path(r"C:\Program Files\MySQL\MySQL Server 8.0\bin"),
        *[Path(p) for p in sorted(glob.glob(r"C:\Program Files\MySQL\MySQL Server 8.*\bin"), reverse=True)],
        *[Path(p) for p in sorted(glob.glob(r"C:\Program Files\MySQL\MySQL Server 9.*\bin"), reverse=True)],
        Path(r"C:\xampp\mysql\bin"),
        *[Path(p) for p in sorted(glob.glob(r"C:\laragon\bin\mysql\mysql-*\bin"), reverse=True)],
        *[Path(p) for p in sorted(glob.glob(r"C:\wamp64\bin\mysql\mysql*\bin"), reverse=True)],
    ]
    which = shutil.which("mysqld")
    if which:
        candidates.append(Path(which).parent)
    for folder in candidates:
        if (folder / "mysqld.exe").exists():
            return folder
    return candidates[0]


BIN = find_mysql_bin()


def running():
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=0.5):
            return True
    except OSError:
        return False


def require_bin():
    if not (BIN / "mysqld.exe").exists():
        raise SystemExit(
            "Không tìm thấy MySQL 8 (mysqld.exe) tại: " + str(BIN) + "\n"
            "Cài MySQL Server 8.0, hoặc đặt biến MYSQL_BIN trỏ tới thư mục bin, ví dụ:\n"
            "  $env:MYSQL_BIN='D:\\MySQL\\MySQL Server 8.0\\bin'"
        )


def start():
    if running():
        if not (LOCAL / "mysql.json").exists():
            raise RuntimeError("Port 13307 đang được dịch vụ khác sử dụng.")
        return
    require_bin()
    subprocess.Popen(
        [
            str(BIN / "mysqld.exe"),
            "--no-defaults",
            f"--basedir={BIN.parent}",
            f"--datadir={DATA}",
            f"--port={PORT}",
            "--bind-address=127.0.0.1",
            "--mysqlx=0",
            "--log-error=techhub.err",
            "--innodb-buffer-pool-size=128M",
        ],
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    for _ in range(90):
        if running():
            return
        time.sleep(1)
    raise RuntimeError("MySQL không khởi động. Xem .local/mysql-data/techhub.err")


def setup():
    import pymysql

    LOCAL.mkdir(exist_ok=True)
    if (LOCAL / "mysql.json").exists():
        start()
        print("Project MySQL already configured, port 13307.")
        return
    if DATA.exists() or (ROOT / ".env").exists() or running():
        raise RuntimeError("Đã có dữ liệu/cấu hình. Không tự ghi đè; hãy kiểm tra thủ công.")
    require_bin()
    subprocess.run(
        [
            str(BIN / "mysqld.exe"),
            "--no-defaults",
            "--initialize-insecure",
            f"--basedir={BIN.parent}",
            f"--datadir={DATA}",
        ],
        check=True,
    )
    start()
    admin_password = secrets.token_urlsafe(32)
    app_password = secrets.token_urlsafe(32)
    test_password = secrets.token_urlsafe(32)
    with pymysql.connect(host="127.0.0.1", port=PORT, user="root", autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("ALTER USER 'root'@'localhost' IDENTIFIED BY %s", (admin_password,))
            cur.execute(
                "CREATE DATABASE techhub_learning CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cur.execute(
                "CREATE DATABASE techhub_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cur.execute("CREATE USER 'techhub'@'127.0.0.1' IDENTIFIED BY %s", (app_password,))
            cur.execute("CREATE USER 'techhub_test'@'127.0.0.1' IDENTIFIED BY %s", (test_password,))
            cur.execute("GRANT ALL ON techhub_learning.* TO 'techhub'@'127.0.0.1'")
            cur.execute("GRANT ALL ON techhub_test.* TO 'techhub_test'@'127.0.0.1'")
    (LOCAL / "mysql.json").write_text(
        json.dumps({"port": PORT, "root_password": admin_password}), encoding="utf-8"
    )
    (ROOT / ".env").write_text(
        f"FLASK_APP=wsgi.py\nSECRET_KEY={secrets.token_hex(32)}\n"
        f"DATABASE_URL=mysql+pymysql://techhub:{app_password}@127.0.0.1:{PORT}/techhub_learning?charset=utf8mb4\n"
        f"TEST_DATABASE_URL=mysql+pymysql://techhub_test:{test_password}@127.0.0.1:{PORT}/techhub_test?charset=utf8mb4\n"
        "MAIL_BACKEND=console\nPUBLIC_BASE_URL=http://127.0.0.1:5000\n"
        "LLM_PROVIDER=demo\nOPENROUTER_API_KEY=\nOPENROUTER_MODEL=openrouter/free\n"
        "OLLAMA_BASE_URL=http://127.0.0.1:11434\nOLLAMA_MODEL=qwen2.5:1.5b\n"
        "GEMINI_API_KEY=\nGEMINI_MODEL=gemini-2.5-flash\n"
        "AI_TIMEOUT_SECONDS=180\nAI_MMR_LAMBDA=0.7\n",
        encoding="utf-8",
    )
    print("Configured isolated MySQL 8; credentials stored locally; existing MySQL80 untouched.")


def stop():
    import pymysql

    cfg = json.loads((LOCAL / "mysql.json").read_text())
    with pymysql.connect(
        host="127.0.0.1", port=PORT, user="root", password=cfg["root_password"]
    ) as conn:
        with conn.cursor() as cur:
            cur.execute("SHUTDOWN")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["setup", "start", "stop"])
    globals()[parser.parse_args().action]()
