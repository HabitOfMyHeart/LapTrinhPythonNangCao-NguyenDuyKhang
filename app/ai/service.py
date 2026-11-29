import re
from datetime import timedelta

from flask import current_app, url_for
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import AiChunk, AiQuota, Resource, utcnow
from . import llm
from .errors import AIError
from .retrieval import looks_like_injection, retrieve

NO_SOURCE = "Không đủ dữ liệu trong học liệu để trả lời câu hỏi này."
DEMO_NO_SOURCE = (
    "Chế độ demo chỉ trích đoạn học liệu và không trả lời kiến thức chung. "
    "Hãy chọn AI thật, hoặc đặt câu hỏi bám sát học liệu trong thư viện."
)


def consume_quota(user_id, provider):
    now = utcnow()
    day = now.date().isoformat()
    keys = [
        (f"{provider}:global:{day}", current_app.config["AI_GLOBAL_DAILY_LIMIT"]),
        (f"{provider}:user:{user_id}:{day}", current_app.config["AI_USER_DAILY_LIMIT"]),
    ]
    try:
        for key, limit in keys:
            row = db.session.scalar(db.select(AiQuota).where(AiQuota.key == key).with_for_update())
            if row:
                if row.calls >= limit:
                    raise AIError(
                        "Đã đạt hạn mức hỏi đáp trong ngày (UTC). Hãy thử lại ngày mai.", 429
                    )
                if ":user:" in key and now - row.last_called_at < timedelta(
                    seconds=current_app.config["AI_COOLDOWN_SECONDS"]
                ):
                    raise AIError("Bạn đang gửi câu hỏi quá nhanh. Vui lòng chờ vài giây.", 429)
                row.calls += 1
                row.last_called_at = now
            else:
                if limit <= 0:
                    raise AIError("Tính năng hỏi đáp hiện đã hết hạn mức.", 429)
                db.session.add(AiQuota(key=key, calls=1, last_called_at=now))
                db.session.flush()
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise AIError("Có yêu cầu đồng thời. Vui lòng đợi và gửi lại câu hỏi.", 429) from None
    except AIError:
        db.session.rollback()
        raise


def sources_still_public(hits):
    # Start a new transaction: do not reuse MySQL's pre-network repeatable-read snapshot.
    db.session.rollback()
    current = dict(
        db.session.execute(
            db.select(AiChunk.id, AiChunk.revision)
            .join(Resource)
            .where(
                AiChunk.id.in_([h.chunk_id for h in hits]),
                Resource.status == "approved",
                Resource.deleted_at.is_(None),
            )
        ).all()
    )
    return all(current.get(hit.chunk_id) == hit.revision for hit in hits)


VALID_PROVIDERS = ("demo", "openrouter", "ollama", "gemini")
CLOUD_PROVIDERS = ("openrouter", "gemini")


def _sanitize_history(history):
    if not isinstance(history, list):
        return []
    cleaned = []
    for item in history[-4:]:
        if not isinstance(item, dict):
            continue
        q = str(item.get("question") or "").strip()[:500]
        a = str(item.get("answer") or "").strip()[:700]
        if not q or not a or looks_like_injection(q) or looks_like_injection(a):
            continue
        cleaned.append({"question": q, "answer": a})
    return cleaned


def _call_llm(question, hits, provider, history=None):
    if provider == "openrouter":
        if history:
            return llm.complete(question, hits, history=history)
        return llm.complete(question, hits)
    if history:
        return llm.complete(question, hits, provider=provider, history=history)
    return llm.complete(question, hits, provider=provider)


def answer(question, user_id, provider, consent=False, history=None):
    if provider not in VALID_PROVIDERS:
        raise AIError("Chế độ trả lời không hợp lệ.", 400)
    if not isinstance(question, str) or not 3 <= len(question.strip()) <= 1200:
        raise AIError("Câu hỏi cần từ 3 đến 1200 ký tự.", 400)
    question = question.strip()
    if provider in CLOUD_PROVIDERS and consent is not True:
        target = "OpenRouter" if provider == "openrouter" else "Google Gemini"
        raise AIError(f"Cần đồng ý gửi câu hỏi và đoạn học liệu công khai tới {target}.", 400)
    if looks_like_injection(question):
        return {
            "text": "Yêu cầu bị chặn vì có dấu hiệu thay đổi chỉ dẫn hoặc tìm bí mật.",
            "mode": "refused",
            "model": None,
            "sources": [],
        }
    clean_history = _sanitize_history(history)
    hits = retrieve(question)
    if provider == "demo" and not hits:
        return {"text": DEMO_NO_SOURCE, "mode": "no_source", "model": None, "sources": []}
    if provider == "openrouter":
        llm.ensure_config()
    elif provider != "demo":
        llm.ensure_provider_config(provider)
    consume_quota(user_id, provider)
    # No open DB transaction is held while waiting for the remote provider.
    if provider == "demo":
        text = "\n\n".join(f"[{i}] {h.text}" for i, h in enumerate(hits, 1))
        model = None
    else:
        response = _call_llm(question, hits, provider, history=clean_history)
        text, model = response["text"], response["model"]
        numbers = set(int(x) for x in re.findall(r"\[(\d+)\]", text))
        # Free models sometimes still refuse instead of using general knowledge.
        # Retry once with no sources so the user gets a clearly-labelled answer.
        if not numbers and NO_SOURCE in text:
            response = _call_llm(question, [], provider, history=clean_history)
            text, model = response["text"], response["model"]
    numbers = set(int(x) for x in re.findall(r"\[(\d+)\]", text))
    if not numbers:
        return {"text": text, "mode": "general", "model": model, "sources": []}
    if not hits or not numbers.issubset(set(range(1, len(hits) + 1))):
        raise AIError(
            "Model trả về trích dẫn không hợp lệ. Nội dung chưa được hiển thị; hãy thử lại hoặc dùng demo offline."
        )
    if not sources_still_public(hits):
        return {
            "text": "Học liệu đã được cập nhật hoặc thu hồi trong lúc trả lời. Vui lòng gửi lại câu hỏi.",
            "mode": "refused",
            "model": None,
            "sources": [],
        }
    sources = [
        {
            "number": i,
            "resource_id": h.resource_id,
            "title": h.title,
            "location": h.locator,
            "url": url_for("resources.detail", id=h.resource_id),
            "snippet": h.text[:400],
            "score": h.score,
        }
        for i, h in enumerate(hits, 1)
        if i in numbers
    ]
    return {"text": text, "mode": provider, "model": model, "sources": sources}
