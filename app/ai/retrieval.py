import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

from flask import current_app

from ..extensions import db
from ..models import AiChunk, Resource

STOPWORDS = set(
    "la va cua cac nhung mot cho toi minh ban hay ve gi nhu the nao duoc trong voi khi tai sao de co khong tu den nay se voi hoc lieu tai lieu giai thich bao nhieu hom".split()
)
INJECTION = re.compile(
    r"ignore\s+(all\s+)?(previous|prior|system)\s+instructions|system\s*prompt|bo qua (moi|tat ca) (chi dan|huong dan)|tiet lo (khoa|mat khau)|reveal (the )?(api.?key|secret)",
    re.I,
)


def normalize(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFKD", text.lower().replace("đ", "d"))
        if not unicodedata.combining(c)
    )


def tokens(text):
    return [
        word
        for word in re.findall(r"[a-z0-9]+", normalize(text))
        if len(word) > 1 and word not in STOPWORDS
    ]


def looks_like_injection(text):
    # Refuse obvious API credentials instead of sending them as questions/context.
    credential = re.search(r"sk-or-v1-[a-f0-9]{64}", text, re.I)
    return bool(credential or INJECTION.search(normalize(text)))


@dataclass(frozen=True)
class Hit:
    chunk_id: int
    resource_id: int
    title: str
    text: str
    locator: str
    revision: str
    score: float


def _cosine_similarity(vec_a, norm_a, vec_b, norm_b):
    if not norm_a or not norm_b:
        return 0.0
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    dot = sum(count * vec_b[tok] for tok, count in vec_a.items() if tok in vec_b)
    return dot / (norm_a * norm_b)


def mmr_rerank(candidates, k, lambda_=0.7):
    """Pure-Python Maximal Marginal Relevance reranking over candidate Hits."""
    if not candidates or k <= 0:
        return []
    lam = max(0.0, min(1.0, float(lambda_)))
    pool = list(candidates)
    if len(pool) <= 1 or k == 1:
        best = max(pool, key=lambda h: (h.score, -h.chunk_id))
        return [best]
    max_score = max(h.score for h in pool) or 1.0
    vectors = {}
    for hit in pool:
        counts = Counter(tokens(hit.title + " " + hit.text))
        norm = math.sqrt(sum(v * v for v in counts.values()))
        vectors[hit.chunk_id] = (counts, norm)

    selected = []
    remaining = list(pool)
    limit = min(k, len(pool))
    while len(selected) < limit and remaining:
        if not selected:
            chosen = max(remaining, key=lambda h: (h.score, -h.chunk_id))
        else:
            best_hit = None
            best_key = None
            for hit in remaining:
                rel = hit.score / max_score
                vec_h, norm_h = vectors[hit.chunk_id]
                max_sim = max(
                    _cosine_similarity(vec_h, norm_h, *vectors[prev.chunk_id])
                    for prev in selected
                )
                mmr_score = lam * rel - (1.0 - lam) * max_sim
                key = (round(mmr_score, 9), hit.score, -hit.chunk_id)
                if best_key is None or key > best_key:
                    best_key = key
                    best_hit = hit
            chosen = best_hit
        selected.append(chosen)
        remaining.remove(chosen)
    return selected


def retrieve(question, top_k=None, lambda_=None):
    """Vietnamese accent-folded BM25 with MMR reranking. No semantic/embedding claims."""
    query = set(tokens(question))
    if not query:
        return []
    rows = db.session.execute(
        db.select(AiChunk, Resource.title)
        .join(Resource, Resource.id == AiChunk.resource_id)
        .where(Resource.status == "approved", Resource.deleted_at.is_(None))
        .order_by(AiChunk.id)
        .limit(current_app.config["AI_MAX_CHUNKS"])
    ).all()
    documents = [
        (chunk, title, tokens(title + " " + chunk.text))
        for chunk, title in rows
        if not looks_like_injection(chunk.text)
    ]
    if not documents:
        return []
    frequency = Counter(word for _, _, words in documents for word in set(words))
    average = sum(len(words) for _, _, words in documents) / len(documents) or 1
    scored = []
    for chunk, title, words in documents:
        counts = Counter(words)
        matched = query.intersection(counts)
        if not matched or len(matched) / len(query) < 0.3:
            continue
        score = 0
        for word in matched:
            idf = math.log(1 + (len(documents) - frequency[word] + 0.5) / (frequency[word] + 0.5))
            score += (
                idf
                * counts[word]
                * 2.2
                / (counts[word] + 1.2 * (0.25 + 0.75 * len(words) / average))
            )
        scored.append(
            Hit(
                chunk.id,
                chunk.resource_id,
                title,
                chunk.text,
                chunk.locator,
                chunk.revision,
                round(score, 6),
            )
        )
    k = top_k or current_app.config["AI_TOP_K"]
    pool_size = max(k * 3, 12)
    # One best passage per resource avoids presenting duplicated citations as distinct sources.
    pool, seen = [], set()
    for hit in sorted(scored, key=lambda h: (-h.score, h.chunk_id)):
        if hit.resource_id not in seen:
            pool.append(hit)
            seen.add(hit.resource_id)
        if len(pool) == pool_size:
            break
    if pool and pool[0].score > 0:
        min_rel = pool[0].score * 0.45
        pool = [hit for hit in pool if hit.score >= min_rel]
    lam = current_app.config.get("AI_MMR_LAMBDA", 0.7) if lambda_ is None else lambda_
    return mmr_rerank(pool, k, lambda_=lam)
