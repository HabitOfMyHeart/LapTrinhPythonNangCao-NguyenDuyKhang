"""Presentation regression checks; all requests use the isolated test database."""

import re
from collections.abc import Callable
from html.parser import HTMLParser

import pytest
from flask import Flask
from flask.testing import FlaskClient


class Elements(HTMLParser):
    def __init__(self, html: str) -> None:
        super().__init__()
        self.ids: dict[str, dict[str, str | None]] = {}
        self.fields: list[str | None] = []
        self.feed(html)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        element_id = attributes.get("id")
        if element_id:
            assert element_id not in self.ids, f"Duplicate id: {element_id}"
            self.ids[element_id] = attributes
        if tag in {"input", "textarea", "select"}:
            self.fields.append(attributes.get("name"))


def test_studio_preserves_form_contract_and_consent_order(
    app: Flask, client: FlaskClient, login: Callable[[], None], monkeypatch: pytest.MonkeyPatch
) -> None:
    login()
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)
    page = client.get("/ai/assistant").get_data(as_text=True)
    studio = page[page.index('<section class="container section ai-workspace">') :]
    elements = Elements(studio)
    assert {
        "ai-form",
        "ai-clear",
        "ai-welcome",
        "ai-conversation",
        "ai-error",
        "ai-count",
        "ai-consent",
        "ai-input-hint",
        "ai-wait-text",
        "question-errors",
        "provider-errors",
        "consent-errors",
        "question",
        "provider",
        "consent",
        "submit",
    } <= elements.ids.keys()
    form_html = re.search(r'<form[^>]*id="ai-form".*?</form>', page, re.S)
    assert form_html is not None
    assert Elements(form_html.group()).fields == [
        "csrf_token",
        "question",
        "provider",
        "consent",
        "submit",
    ]
    assert elements.ids["ai-form"]["method"] == "post"
    assert elements.ids["ai-form"]["action"] == "/ai/assistant"
    assert int(elements.ids["ai-form"]["data-timeout"] or "0") > 0
    assert elements.ids["question"]["minlength"] == "3"
    assert elements.ids["question"]["maxlength"] == "1200"
    assert elements.ids["question"]["aria-describedby"] == "question-errors ai-input-hint"
    assert elements.ids["ai-conversation"]["role"] == "log"
    assert elements.ids["ai-conversation"]["tabindex"] == "0"
    assert elements.ids["ai-error"]["role"] == "alert"
    assert "AI thật · OpenRouter Free Router" in page
    assert "Demo offline · Không dùng LLM" in page
    assert page.count("data-ai-question=") == 3


@pytest.mark.parametrize("configured", [False, True])
def test_studio_preserves_provider_status_and_privacy(
    app: Flask,
    client: FlaskClient,
    login: Callable[[], None],
    monkeypatch: pytest.MonkeyPatch,
    configured: bool,
) -> None:
    login()
    monkeypatch.setitem(app.config, "OPENROUTER_API_KEY", "test-only" if configured else "")
    monkeypatch.setitem(app.config, "AI_USER_DAILY_LIMIT", 17)
    monkeypatch.setitem(app.config, "AI_GLOBAL_DAILY_LIMIT", 123)
    monkeypatch.setitem(app.config, "AI_COOLDOWN_SECONDS", 9)
    page = client.get("/ai/assistant").get_data(as_text=True)
    assert ("✓ Đã cấu hình kết nối" in page) is configured
    assert ("Chưa cấu hình khóa OpenRouter" in page) is not configured
    for notice in (
        "Không tự chuyển sang model trả phí hoặc demo.",
        "tối đa 4 đoạn học liệu công khai",
        "Không gửi tài khoản, tệp gốc",
        "Không lưu câu hỏi hoặc câu trả lời trên máy chủ.",
        "AI không nhận lịch sử hội thoại.",
        "17 lượt/người/ngày",
        "123 lượt toàn hệ thống/ngày (UTC)",
        "cách nhau 9 giây",
        "BM25, không phải semantic/embedding",
        "PDF scan chưa có OCR.",
        "AI có thể sai; hãy kiểm tra nguồn.",
    ):
        assert notice in page
