"""Rendering and interaction contracts for the library's printed-catalog layout."""

import re
from collections.abc import Callable
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

import pytest
from flask import Flask
from flask.testing import FlaskClient

from app.extensions import db
from app.models import Resource


class _Tags(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag, dict(attrs)))


def _tags(html: str, name: str) -> list[dict[str, str | None]]:
    parser = _Tags()
    parser.feed(html)
    return [attrs for tag, attrs in parser.tags if tag == name]


def _selected(html: str, name: str) -> str | None:
    match = re.search(rf'<select\b[^>]*name="{name}"[^>]*>(.*?)</select>', html, re.S)
    assert match is not None
    return next(attrs["value"] for attrs in _tags(match[1], "option") if "selected" in attrs)


@pytest.mark.parametrize("extension", ["pdf", "docx", "pptx"])
def test_catalog_cards_and_file_detail(
    client: FlaskClient, upload: Callable[..., int], extension: str
) -> None:
    resource_id = upload(extension=extension, approved=True, title="Python cho hành trình mới")
    for path in ("/resources", "/"):
        response = client.get(path)
        assert response.status_code == 200
        html = response.get_data(as_text=True)
        for value in ("resource-card", "resource-title", "resource-meta", "Python nâng cao", "student"):
            assert value in html
        assert f"{extension.upper()} · " in html
        assert f'href="/resources/{resource_id}"' in html
        assert 'class="file-symbol"' not in html
    html = client.get(f"/resources/{resource_id}").get_data(as_text=True)
    assert "/static/css/techhub.css" in html
    assert 'class="detail-grid"' in html
    assert 'class="file-cover"' in html and 'class="stamp blue"' in html
    assert f'href="/resources/{resource_id}/download"' in html
    assert "Về học liệu này" in html and "Lượt phục vụ tải" in html
    assert f"/resources/{resource_id}/delete" not in html
    assert f"/resources/{resource_id}/bookmark" not in html


def test_filters_and_pagination_keep_query(
    app: Flask, client: FlaskClient, upload: Callable[..., int], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(app.config, "PER_PAGE", 1)
    upload(approved=True, title="Python bài thứ nhất")
    upload(approved=True, title="Python bài thứ hai")
    upload(title="Python chưa công khai")
    query = {
        "q": "Python",
        "subject_id": "1",
        "category_id": "1",
        "type": "pdf",
        "tag": "python",
        "sort": "downloads",
        "page": "2",
    }
    response = client.get("/resources", query_string=query)
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "/static/css/techhub.css" in html
    assert "2 học liệu" in html and "Trang 2 / 2" in html
    assert "Python chưa công khai" not in html
    inputs = {attrs.get("name"): attrs.get("value") for attrs in _tags(html, "input")}
    assert inputs["q"] == "Python" and inputs["tag"] == "python"
    for name in ("subject_id", "category_id", "type", "sort"):
        assert _selected(html, name) == query[name]
    page_links = [
        parse_qs(urlsplit(attrs.get("href") or "").query)
        for attrs in _tags(html, "a")
        if "page=" in (attrs.get("href") or "")
    ]
    assert page_links
    assert any(link["page"] == ["1"] for link in page_links)
    for link in page_links:
        for name, value in query.items():
            if name != "page":
                assert link[name] == [value]


def test_personal_filters_and_empty_state(
    client: FlaskClient, login: Callable[..., None], upload: Callable[..., int]
) -> None:
    upload()
    login()
    html = client.get(
        "/resources/mine?q=Python&subject_id=1&category_id=1&status=pending&type=pdf"
    ).get_data(as_text=True)
    inputs = {attrs.get("name"): attrs for attrs in _tags(html, "input")}
    for name, value in (("subject_id", "1"), ("category_id", "1"), ("status", "pending")):
        assert inputs[name]["type"] == "hidden" and inputs[name]["value"] == value
    assert 'action="/resources/mine"' in html
    assert "Chờ duyệt" in html and "1 học liệu" in html
    html = client.get("/resources/bookmarks?q=không-có").get_data(as_text=True)
    assert 'action="/resources/bookmarks"' in html
    assert "Chưa tìm thấy học liệu" in html and "0 học liệu" in html
    assert 'href="/resources"' in html


@pytest.mark.parametrize(
    ("username", "editable", "moderates"),
    [("student", True, False), ("moderator", False, True), ("admin", True, True)],
)
def test_private_detail_preserves_access_actions_and_csrf(
    app: Flask,
    client: FlaskClient,
    upload: Callable[..., int],
    login: Callable[..., None],
    monkeypatch: pytest.MonkeyPatch,
    username: str,
    editable: bool,
    moderates: bool,
) -> None:
    resource_id = upload()
    assert client.get(f"/resources/{resource_id}").status_code == 404
    login(username)
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)
    response = client.get(f"/resources/{resource_id}")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Chờ duyệt" in html
    assert (f"/resources/{resource_id}/edit" in html) == editable
    assert (f"/resources/{resource_id}/delete" in html) == editable
    assert ("Quyết định kiểm duyệt" in html) == moderates
    assert f"/resources/{resource_id}/bookmark" not in html
    assert f"/resources/{resource_id}/comments" not in html
    for form in re.findall(r'<form\b[^>]*method="post"[^>]*>(.*?)</form>', html, re.S):
        assert any(attrs.get("name") == "csrf_token" for attrs in _tags(form, "input"))
    if editable:
        assert 'data-confirm="Xóa học liệu và tệp?' in html
        assert client.post(f"/resources/{resource_id}/delete").status_code == 400


def test_bookmark_comments_and_history_still_work(
    app: Flask,
    client: FlaskClient,
    upload: Callable[..., int],
    login: Callable[..., None],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    resource_id = upload(approved=True)
    login()
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)
    html = client.get(f"/resources/{resource_id}").get_data(as_text=True)
    assert "Lịch sử xử lý học liệu" in html
    assert f'action="/resources/{resource_id}/comments"' in html
    token = next(
        attrs["value"] for attrs in _tags(html, "input") if attrs.get("name") == "csrf_token"
    )
    response = client.post(
        f"/resources/{resource_id}/bookmark", data={"enabled": "1", "csrf_token": token}
    )
    assert response.status_code == 302
    html = client.get(f"/resources/{resource_id}").get_data(as_text=True)
    assert 'name="enabled" value="0"' in html and "Đã lưu · Bỏ lưu" in html
    assert (
        client.post(
            f"/resources/{resource_id}/comments",
            data={"body": "Học liệu rất hữu ích!", "csrf_token": token},
        ).status_code
        == 302
    )
    html = client.get(f"/resources/{resource_id}").get_data(as_text=True)
    assert "Học liệu rất hữu ích!" in html and "Ẩn bình luận" in html


def test_catalog_text_remains_escaped(client: FlaskClient, upload: Callable[..., int]) -> None:
    resource_id = upload(approved=True)
    item = db.session.get(Resource, resource_id)
    assert item is not None
    malicious = '<script>alert("cover")</script>'
    item.title = malicious
    item.description = malicious
    item.file.original_name = malicious + ".pdf"
    db.session.commit()
    for path in ("/resources", f"/resources/{resource_id}"):
        html = client.get(path).get_data(as_text=True)
        assert malicious not in html
        assert "&lt;script&gt;" in html
    html = client.get("/resources", query_string={"q": malicious}).get_data(as_text=True)
    assert malicious not in html
    assert (
        next(attrs["value"] for attrs in _tags(html, "input") if attrs.get("name") == "q")
        == malicious
    )
