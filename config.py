import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent


def settings():
    load_dotenv(ROOT / ".env")
    return dict(
        SECRET_KEY=os.getenv("SECRET_KEY"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True},
        UPLOAD_FOLDER=str(ROOT / os.getenv("UPLOAD_FOLDER", "storage/uploads")),
        MAX_CONTENT_LENGTH=11 * 1024 * 1024,
        MAX_FILE_SIZE=10 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("APP_ENV") == "production",
        MAIL_BACKEND=os.getenv("MAIL_BACKEND", "console"),
        MAIL_SUPPRESS_SEND=os.getenv("MAIL_BACKEND", "console") != "smtp",
        MAIL_SERVER=os.getenv("MAIL_SERVER", "localhost"),
        MAIL_PORT=int(os.getenv("MAIL_PORT", "587")),
        MAIL_USE_TLS=os.getenv("MAIL_USE_TLS", "true").lower() == "true",
        MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
        MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
        MAIL_DEFAULT_SENDER=os.getenv("MAIL_DEFAULT_SENDER", "techhub@localhost"),
        PUBLIC_BASE_URL=os.getenv("PUBLIC_BASE_URL", "http://127.0.0.1:5000"),
        RESET_MAX_AGE=1800,
        PER_PAGE=9,
        LLM_PROVIDER=os.getenv("LLM_PROVIDER", "demo"),
        OPENROUTER_API_KEY=os.getenv("OPENROUTER_API_KEY", ""),
        OPENROUTER_MODEL=os.getenv("OPENROUTER_MODEL", "openrouter/free"),
        OLLAMA_BASE_URL=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
        OLLAMA_MODEL=os.getenv("OLLAMA_MODEL", "qwen2.5:3b"),
        GEMINI_API_KEY=os.getenv("GEMINI_API_KEY", ""),
        GEMINI_MODEL=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        AI_MMR_LAMBDA=float(os.getenv("AI_MMR_LAMBDA", "0.7")),
        AI_TIMEOUT_SECONDS=int(os.getenv("AI_TIMEOUT_SECONDS", "60")),
        AI_USER_DAILY_LIMIT=int(os.getenv("AI_USER_DAILY_LIMIT", "20")),
        AI_GLOBAL_DAILY_LIMIT=int(os.getenv("AI_GLOBAL_DAILY_LIMIT", "45")),
        AI_COOLDOWN_SECONDS=int(os.getenv("AI_COOLDOWN_SECONDS", "10")),
        AI_TOP_K=4,
        AI_MAX_CHUNKS=5000,
    )
