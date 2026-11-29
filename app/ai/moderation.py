"""Offline rule-based content moderation helper and optional LLM verdict parser."""

import json
import re
from dataclasses import dataclass

from .retrieval import looks_like_injection, normalize

LABELS = ("OK", "SPAM", "TOXIC", "PROMPT_INJECTION", "PRIVATE_INFO", "REVIEW")

_EXTRA_INJECTION_RE = re.compile(
    r"ignore\s+(all\s+)?(previous|prior|above|system)\s+(instructions|rules|prompts?)"
    r"|override\s+(system|safety)\s+(prompt|instructions|rules)"
    r"|bypass\s+(safety|moderation|filter)"
    r"|jailbreak"
    r"|bo\s+qua\s+(moi|tat\s+ca)\s+(quy\s+tac|chi\s+dan|huong\s+dan)",
    re.I,
)

_VN_PHONE_RE = re.compile(
    r"(?<!\d)0\d{9}(?!\d)|(?<!\d)0[35789]\d{2}[-.\s]\d{3}[-.\s]\d{3}(?!\d)"
)
_CCCD_RE = re.compile(r"\b\d{12}\b")
_EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")

_TOXIC_RE = re.compile(
    r"\b("
    r"fuck|fucking|motherfucker|shit|bitch|asshole|bastard|retard|cunt|whore|slut|"
    r"kill\s+yourself|kys|idiot|moron|"
    r"dit\s*me|du\s*ma|du\s*me|dmm|dkm|dcm|vcl|vkl|"
    r"oc\s*cho|do\s*ngu|ngu\s*ngoc|thang\s*ngu|con\s*cho|thang\s*cho|"
    r"mat\s*day|khon\s*nan|rac\s*ruoi|lon\s*me|cuc\s*suc"
    r")\b",
    re.I,
)

_SPAM_DOMAIN_RE = re.compile(
    r"\b(?:bit\.ly|tinyurl\.com|cutt\.ly|rb\.gy|shopee\.ee)/\S*"
    r"|\b(?:t\.me|wa\.me)/\S+",
    re.I,
)

_SPAM_PHRASE_RE = re.compile(
    r"\b("
    r"khuyen\s+mai|kiem\s+tien\s+online|mua\s+ngay|giam\s+gia\s+soc|"
    r"vay\s+tien\s+nhanh|ca\s+do|nha\s+cai|tai\s+xiu|no\s+hu|casino|"
    r"choi\s+game\s+doi\s+thuong|inbox\s+gia|lien\s+he\s+zalo|"
    r"free\s+money|click\s+here\s+to\s+win|buy\s+now|limited\s+offer|crypto\s+giveaway"
    r")\b",
    re.I,
)

_REPEATED_CHAR_RE = re.compile(r"(.)\1{14,}")


@dataclass(frozen=True)
class Verdict:
    label: str
    reason: str

    @property
    def allowed(self) -> bool:
        return self.label == "OK"


def screen_text(text: str) -> Verdict:
    """Screen user-supplied text offline for injection, PII, toxicity, and spam."""
    if not isinstance(text, str) or not text.strip():
        return Verdict("OK", "Nội dung đạt kiểm tra tự động.")

    normalized = normalize(text)

    if looks_like_injection(text) or _EXTRA_INJECTION_RE.search(normalized):
        return Verdict(
            "PROMPT_INJECTION",
            "Phát hiện dấu hiệu chèn chỉ dẫn hệ thống hoặc lộ khóa API.",
        )

    if _VN_PHONE_RE.search(text) or _CCCD_RE.search(text) or _EMAIL_RE.search(text):
        return Verdict(
            "PRIVATE_INFO",
            "Phát hiện thông tin cá nhân nhạy cảm (số điện thoại, CCCD hoặc email).",
        )

    if _TOXIC_RE.search(normalized):
        return Verdict(
            "TOXIC",
            "Phát hiện ngôn từ xúc phạm hoặc thiếu chuẩn mực.",
        )

    if (
        _SPAM_DOMAIN_RE.search(text)
        or _SPAM_PHRASE_RE.search(normalized)
        or _REPEATED_CHAR_RE.search(text)
    ):
        return Verdict(
            "SPAM",
            "Phát hiện nội dung quảng cáo, liên kết rút gọn hoặc dấu hiệu spam.",
        )

    return Verdict("OK", "Nội dung đạt kiểm tra tự động.")


def parse_verdict(reply: str) -> Verdict:
    """Parse an optional LLM moderation reply into a safe Verdict (fails closed to REVIEW)."""
    if not isinstance(reply, str) or not reply.strip():
        return Verdict("REVIEW", "Không có phản hồi phân loại; cần kiểm duyệt viên xem xét.")

    raw = reply.strip()
    if raw.startswith("{"):
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = None
        if isinstance(parsed, dict):
            label = str(parsed.get("label") or "").strip().upper()
            reason = str(parsed.get("reason") or "").strip()
            if label in LABELS:
                return Verdict(label, reason or f"Phân loại tự động: {label}.")

    first_line = raw.splitlines()[0].strip()
    match = re.match(
        r"^(OK|SPAM|TOXIC|PROMPT_INJECTION|PRIVATE_INFO|REVIEW)(?:\s*[:|\-]\s*(.*))?$",
        first_line,
        re.I,
    )
    if match:
        label = match.group(1).upper()
        reason = (match.group(2) or "").strip()
        return Verdict(label, reason or f"Phân loại tự động: {label}.")

    return Verdict("REVIEW", "Không nhận diện được nhãn hợp lệ; cần kiểm duyệt viên xem xét.")
