"""Offline deterministic tag suggestion and extractive summarization for Vietnamese/English text."""

import re
from collections import Counter

from .retrieval import STOPWORDS, normalize

EXTRA_STOPWORDS = STOPWORDS | set(
    (
        # Vietnamese filler/function words
        "bai viet huong dan phan muc sau day giup nhieu hon rat can phai nen bang qua theo "
        "hoac ma da dang bi do vi boi cung moi ra vao len xuong truoc giua tren duoi het "
        "xem them chi tiet vi du thuc hanh hoc tap sinh vien mon noi dung tong quan gioi thieu "
        "ung dung su dung cach dung lam gi sao lai day nay kia do no chung ta ho ban than "
        "nhung dieu quan trong co ban nang cao he thong tinh nang chuc nang "
        # English common stopwords
        "the and for with this that from into have been will your about using use how what why "
        "when where are was were not but can all more also than then only such each which their "
        "there these those you our out any may one two new via per etc"
    ).split()
)

# Curated technical vocabulary (accent-folded pattern -> canonical lowercase display tag).
CURATED_TERMS = (
    ("application factory", "application factory"),
    ("flask wtf", "flask-wtf"),
    ("flask login", "flask-login"),
    ("flask mail", "flask-mail"),
    ("rest api", "rest api"),
    ("co so du lieu", "cơ sở dữ liệu"),
    ("lap trinh web", "lập trình web"),
    ("mang may tinh", "mạng máy tính"),
    ("cau truc du lieu", "cấu trúc dữ liệu"),
    ("bao mat", "bảo mật"),
    ("kiem thu", "kiểm thử"),
    ("thuat toan", "thuật toán"),
    ("khoa chinh", "khóa chính"),
    ("khoa ngoai", "khóa ngoại"),
    ("machine learning", "machine learning"),
    ("deep learning", "deep learning"),
    ("docker compose", "docker-compose"),
    ("sqlalchemy", "sqlalchemy"),
    ("openrouter", "openrouter"),
    ("javascript", "javascript"),
    ("typescript", "typescript"),
    ("postgresql", "postgresql"),
    ("kubernetes", "kubernetes"),
    ("migration", "migration"),
    ("blueprint", "blueprint"),
    ("transaction", "transaction"),
    ("bootstrap", "bootstrap"),
    ("markdown", "markdown"),
    ("werkzeug", "werkzeug"),
    ("alembic", "alembic"),
    ("fastapi", "fastapi"),
    ("python", "python"),
    ("django", "django"),
    ("docker", "docker"),
    ("pytest", "pytest"),
    ("jinja2", "jinja2"),
    ("sqlite", "sqlite"),
    ("ollama", "ollama"),
    ("gemini", "gemini"),
    ("socket", "socket"),
    ("flask", "flask"),
    ("mysql", "mysql"),
    ("redis", "redis"),
    ("react", "react"),
    ("linux", "linux"),
    ("oauth", "oauth"),
    ("csrf", "csrf"),
    ("http", "http"),
    ("json", "json"),
    ("smtp", "smtp"),
    ("html", "html"),
    ("bm25", "bm25"),
    ("sql", "sql"),
    ("orm", "orm"),
    ("api", "api"),
    ("git", "git"),
    ("css", "css"),
    ("jwt", "jwt"),
    ("tcp", "tcp"),
    ("pdf", "pdf"),
    ("rag", "rag"),
    ("llm", "llm"),
    ("mmr", "mmr"),
)

_MARKDOWN_CODE_BLOCK = re.compile(r"```.*?```", re.S)
_MARKDOWN_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_MARKDOWN_NOISE = re.compile(r"[#*_`>~|]+")
_WORD_RE = re.compile(r"[0-9a-zA-ZÀ-ỹĐđ][0-9a-zA-ZÀ-ỹĐđ\-]{1,}")
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")


def _strip_markdown(text: str) -> str:
    cleaned = _MARKDOWN_CODE_BLOCK.sub(" ", text or "")
    cleaned = _MARKDOWN_LINK.sub(r"\1", cleaned)
    cleaned = _MARKDOWN_NOISE.sub(" ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _extract_word_pairs(text: str) -> list[tuple[str, str]]:
    """Return list of (accent-folded token, clean lowercase display token)."""
    pairs: list[tuple[str, str]] = []
    for raw in _WORD_RE.findall(text):
        disp = raw.strip("-").lower()
        if len(disp) < 2 or len(disp) > 32 or disp.isdigit():
            continue
        folded = normalize(disp).replace("-", " ").strip()
        if not folded or len(folded) < 2:
            continue
        pairs.append((folded, disp))
    return pairs


def suggest_tags(title: str, text: str, limit: int = 5, provider: str = "offline") -> list[str]:
    """Suggest up to `limit` lowercase tags deterministically offline (zero network calls)."""
    del provider  # Offline deterministic mode is always used to guarantee fast zero-network latency.
    cap = max(0, min(int(limit), 8))
    if cap == 0:
        return []

    clean_title = _strip_markdown(title or "")
    clean_body = _strip_markdown(text or "")
    if not clean_title and not clean_body:
        return []

    folded_title = " " + re.sub(r"[^a-z0-9]+", " ", normalize(clean_title)) + " "
    folded_body = " " + re.sub(r"[^a-z0-9]+", " ", normalize(clean_body)) + " "

    scores: dict[str, float] = {}
    display_map: dict[str, str] = {}

    # 1. Score curated domain terms with higher precision.
    for pattern, canonical in CURATED_TERMS:
        needle = f" {pattern} "
        title_hits = folded_title.count(needle)
        body_hits = folded_body.count(needle)
        if title_hits or body_hits:
            key = pattern
            scores[key] = scores.get(key, 0.0) + title_hits * 5.0 + body_hits * 2.5
            display_map[key] = canonical

    # 2. Score general Vietnamese/English unigrams & bigrams.
    for segment, weight in ((clean_title, 2.5), (clean_body, 1.0)):
        pairs = _extract_word_pairs(segment)
        for folded, disp in pairs:
            if folded in EXTRA_STOPWORDS or len(folded) < 3:
                continue
            scores[folded] = scores.get(folded, 0.0) + weight
            display_map.setdefault(folded, disp)
        for (f1, d1), (f2, d2) in zip(pairs, pairs[1:]):
            if f1 in EXTRA_STOPWORDS or f2 in EXTRA_STOPWORDS:
                continue
            if f1 == f2 or len(f1) < 2 or len(f2) < 2:
                continue
            bigram_key = f"{f1} {f2}"
            bigram_disp = f"{d1} {d2}"
            if len(bigram_disp) <= 32:
                scores[bigram_key] = scores.get(bigram_key, 0.0) + weight * 1.4
                display_map.setdefault(bigram_key, bigram_disp)

    ranked = sorted(scores.items(), key=lambda item: (-item[1], len(item[0]), item[0]))

    tags: list[str] = []
    covered_words: set[str] = set()
    for key, _score in ranked:
        candidate = display_map[key].strip().lower()
        if not candidate or len(candidate) > 40 or candidate in tags:
            continue
        parts = set(key.split())
        # Avoid adding a single word if it is already covered by a selected multi-word tag.
        if len(parts) == 1 and parts.issubset(covered_words):
            continue
        tags.append(candidate)
        covered_words.update(parts)
        if len(tags) >= cap:
            break
    return tags


def _truncate_clean(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    if max_chars <= 1:
        return text[:max_chars]
    cut = text[: max_chars - 1].rsplit(" ", 1)[0].rstrip(" ,;:-")
    if not cut:
        cut = text[: max_chars - 1]
    return cut + "…"


def summarize_text(
    title: str, text: str, max_chars: int = 240, provider: str = "offline"
) -> str:
    """Create a concise extractive Vietnamese/English summary within `max_chars`."""
    del provider
    budget = max(20, int(max_chars))
    clean_title = _strip_markdown(title or "")
    raw_body = _MARKDOWN_CODE_BLOCK.sub(" ", text or "")
    raw_body = _MARKDOWN_LINK.sub(r"\1", raw_body)
    raw_body = _MARKDOWN_NOISE.sub(" ", raw_body)

    sentences = [
        re.sub(r"\s+", " ", part).strip()
        for part in _SENTENCE_SPLIT.split(raw_body)
        if len(part.strip()) >= 8
    ]
    if not sentences:
        fallback = clean_title or re.sub(r"\s+", " ", raw_body).strip()
        return _truncate_clean(fallback, budget)

    title_words = {
        f for f, _ in _extract_word_pairs(clean_title) if f not in EXTRA_STOPWORDS
    }
    doc_freq = Counter(
        f
        for sent in sentences
        for f, _ in _extract_word_pairs(sent)
        if f not in EXTRA_STOPWORDS
    )

    scored: list[tuple[float, int, str]] = []
    for idx, sent in enumerate(sentences):
        words = [f for f, _ in _extract_word_pairs(sent) if f not in EXTRA_STOPWORDS]
        unique = set(words)
        tf_score = sum(doc_freq[w] for w in unique) / (len(words) + 4)
        title_bonus = 1.5 * len(unique & title_words)
        lead_bonus = 1.2 if idx == 0 else (0.5 if idx == 1 else 0.0)
        scored.append((tf_score + title_bonus + lead_bonus, idx, sent))

    scored.sort(key=lambda item: (-item[0], item[1]))

    chosen_indices: list[int] = []
    used_len = 0
    for _score, idx, sent in scored:
        sep = 1 if chosen_indices else 0
        if used_len + sep + len(sent) <= budget:
            chosen_indices.append(idx)
            used_len += sep + len(sent)
        elif not chosen_indices:
            return _truncate_clean(sent, budget)
        if used_len >= int(budget * 0.85):
            break

    chosen_indices.sort()
    summary = " ".join(sentences[i] for i in chosen_indices)
    return _truncate_clean(summary, budget)
