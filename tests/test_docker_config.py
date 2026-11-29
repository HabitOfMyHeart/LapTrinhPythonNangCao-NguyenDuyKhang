import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCKERFILE = ROOT / "Dockerfile"
COMPOSE_FILE = ROOT / "docker-compose.yml"
DOCKERIGNORE = ROOT / ".dockerignore"
ENTRYPOINT = ROOT / "scripts" / "docker-entrypoint.sh"
PACKAGE_RELEASE = ROOT / "scripts" / "package_release.py"


def _load_package_release():
    spec = importlib.util.spec_from_file_location("package_release", PACKAGE_RELEASE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_docker_files_exist():
    for path in (DOCKERFILE, COMPOSE_FILE, DOCKERIGNORE, ENTRYPOINT):
        assert path.is_file(), f"Missing required Docker file: {path.name}"


def test_entrypoint_lf_and_commands():
    raw = ENTRYPOINT.read_bytes()
    assert b"\r" not in raw, "scripts/docker-entrypoint.sh must use LF line endings only"
    text = raw.decode("utf-8")
    assert text.startswith("#!/bin/sh\n")
    assert "set -e" in text
    assert "socket.create_connection" in text
    assert "DATABASE_URL" in text
    assert "python -X utf8 -m flask --app wsgi db upgrade" in text
    assert 'if [ "${SEED_DEMO:-0}" = "1" ]; then' in text
    assert "python -X utf8 -m flask --app wsgi seed-demo" in text
    assert "python -X utf8 -m flask --app wsgi ai index-resources" in text
    assert "exec python -X utf8 -m waitress --listen=0.0.0.0:5000 wsgi:app" in text


def test_dockerfile_security_and_runtime():
    text = DOCKERFILE.read_text(encoding="utf-8")
    assert "FROM python:3.13-slim" in text
    for env_var in (
        "PYTHONDONTWRITEBYTECODE=1",
        "PYTHONUNBUFFERED=1",
        "PYTHONUTF8=1",
        "PIP_NO_CACHE_DIR=1",
    ):
        assert env_var in text
    assert "requirements.txt" in text
    for copied in ("app", "migrations", "config.py", "wsgi.py", "scripts/docker-entrypoint.sh"):
        assert copied in text
    assert "/app/storage/uploads" in text
    assert "chmod +x" in text
    assert re.search(r"^\s*USER\s+techhub\s*$", text, re.MULTILINE)
    assert re.search(r"^\s*EXPOSE\s+5000\s*$", text, re.MULTILINE)
    assert "HEALTHCHECK" in text
    assert "http://127.0.0.1:5000/api/v1/health" in text
    assert "urllib.request" in text
    assert "curl" not in text.lower()
    assert 'ENTRYPOINT ["./scripts/docker-entrypoint.sh"]' in text


def test_compose_services_env_and_no_hardcoded_secrets():
    text = COMPOSE_FILE.read_text(encoding="utf-8")
    assert "image: mysql:8.0" in text
    assert "--character-set-server=utf8mb4" in text
    assert "--collation-server=utf8mb4_unicode_ci" in text
    assert "${MYSQL_DATABASE:-techhub_learning}" in text
    assert "${MYSQL_USER:-techhub_user}" in text
    assert "${MYSQL_PASSWORD:?Set MYSQL_PASSWORD in .env}" in text
    assert "${MYSQL_ROOT_PASSWORD:?Set MYSQL_ROOT_PASSWORD in .env}" in text
    assert "mysql_data:/var/lib/mysql" in text
    assert "mysqladmin ping" in text

    assert "condition: service_healthy" in text
    assert '"127.0.0.1:5000:5000"' in text
    assert "uploads_data:/app/storage/uploads" in text
    for env_key in (
        "SECRET_KEY:",
        "DATABASE_URL:",
        "MAIL_BACKEND:",
        "LLM_PROVIDER:",
        "OPENROUTER_API_KEY:",
        "OPENROUTER_MODEL:",
        "OLLAMA_BASE_URL:",
        "OLLAMA_MODEL:",
        "GEMINI_API_KEY:",
        "GEMINI_MODEL:",
        "SEED_DEMO:",
    ):
        assert env_key in text

    assert "image: ollama/ollama:latest" in text
    assert 'profiles: ["ai-local"]' in text
    assert "ollama_data:/root/.ollama" in text


def test_no_hardcoded_secrets_in_docker_assets():
    secret_patterns = [
        re.compile(r"sk-or-v1-[a-fA-F0-9]{16,}"),
        re.compile(r"AIza[0-9A-Za-z_-]{20,}"),
        re.compile(r"(?:SECRET_KEY|PASSWORD|API_KEY)\s*[:=]\s*['\"]?[A-Za-z0-9+/=_-]{16,}['\"]?\s*$"),
    ]
    for path in (DOCKERFILE, COMPOSE_FILE, DOCKERIGNORE, ENTRYPOINT):
        content = path.read_text(encoding="utf-8")
        for line in content.splitlines():
            if "${" in line:
                continue
            for pattern in secret_patterns:
                assert not pattern.search(line), f"Potential hardcoded secret in {path.name}: {line}"


def test_dockerignore_excludes_sensitive_and_generated_paths():
    lines = {line.strip() for line in DOCKERIGNORE.read_text(encoding="utf-8").splitlines()}
    for required in (
        ".venv",
        ".local",
        "storage",
        "dist",
        "docs/reference",
        "docs/report/rendered",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".env",
        "*.pyc",
        "*.log",
    ):
        assert required in lines, f"Missing .dockerignore entry: {required}"


def test_package_release_includes_docker_files():
    pkg = _load_package_release()
    for name in ("Dockerfile", "docker-compose.yml", ".dockerignore"):
        assert name in pkg.TOP_FILES
    included = {rel for _, rel in pkg.source_files()}
    for name in (
        "Dockerfile",
        "docker-compose.yml",
        ".dockerignore",
        "scripts/docker-entrypoint.sh",
    ):
        assert name in included, f"{name} not included in release source_files()"
