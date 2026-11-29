import io
from pathlib import Path

import pytest

from app.extensions import db
from app.models import Bookmark, Comment, Download, ModerationLog, Resource, User
from app.services.analytics import dashboard


@pytest.mark.parametrize("extension", ["pdf", "docx", "pptx"])
def test_real_upload_formats(client, auth, upload, extension):
    id = upload(extension)
    resource = db.session.get(Resource, id)
    assert resource.status == "pending" and resource.file.extension == extension
    assert len(resource.file.checksum_sha256) == 64
    assert client.get(f"/api/v1/resources/{id}").status_code == 404
    assert client.get(f"/api/v1/resources/{id}", headers=auth()).status_code == 200


def test_full_moderation_download_search_cycle(client, auth, upload):
    id = upload()
    assert client.get("/api/v1/resources").json["meta"]["total"] == 0
    assert client.get(f"/resources/{id}/download").status_code == 404
    assert client.get(f"/api/v1/resources/{id}/download", headers=auth("other")).status_code == 404
    assert (
        client.post(f"/api/v1/moderation/{id}/approve", headers=auth(), json={}).status_code == 403
    )
    assert (
        client.post(
            f"/api/v1/moderation/{id}/approve", headers=auth("moderator"), json={}
        ).status_code
        == 200
    )
    assert client.get("/api/v1/resources?q=Python&type=pdf&tag=python").json["meta"]["total"] == 1
    assert client.head(f"/resources/{id}/download").status_code == 200
    assert db.session.scalar(db.select(db.func.count(Download.id))) == 0
    response = client.get(f"/resources/{id}/download")
    assert response.status_code == 200 and response.data.startswith(b"%PDF-")
    assert db.session.scalar(db.select(db.func.count(Download.id))) == 1
    assert db.session.scalar(db.select(ModerationLog)).action == "approve"


def test_reject_reason_and_resubmit(client, auth, upload):
    id = upload()
    assert (
        client.post(
            f"/api/v1/moderation/{id}/reject", headers=auth("moderator"), json={}
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/v1/moderation/{id}/reject",
            headers=auth("moderator"),
            json={"reason": "Thiếu mô tả nguồn"},
        ).status_code
        == 200
    )
    assert db.session.get(Resource, id).rejection_reason == "Thiếu mô tả nguồn"
    assert (
        client.patch(
            f"/api/v1/resources/{id}", headers=auth(), json={"title": "Đã bổ sung nguồn"}
        ).json["data"]["status"]
        == "pending"
    )


def test_edit_approved_private_again(client, auth, upload):
    id = upload(approved=True)
    assert (
        client.patch(
            f"/api/v1/resources/{id}", headers=auth("other"), json={"title": "Không được sửa"}
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/resources/{id}", headers=auth(), json={"title": "Tiêu đề cập nhật"}
        ).json["data"]["status"]
        == "pending"
    )
    assert client.get(f"/resources/{id}/download").status_code == 404
    assert client.get("/api/v1/resources").json["meta"]["total"] == 0


def test_hide_cannot_bypass_by_owner(client, auth, upload):
    id = upload(approved=True)
    assert (
        client.post(
            f"/api/v1/moderation/{id}/hide",
            headers=auth("moderator"),
            json={"reason": "Cần xem lại nguồn"},
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/v1/resources/{id}", headers=auth(), json={"title": "Cố đăng lại"}
        ).status_code
        == 403
    )
    assert client.get(f"/resources/{id}").status_code == 404


def test_invalid_transition(client, auth, upload):
    id = upload(approved=True)
    assert (
        client.post(
            f"/api/v1/moderation/{id}/approve", headers=auth("moderator"), json={}
        ).status_code
        == 409
    )


def test_soft_delete_removes_bytes(app, client, auth, upload):
    id = upload(approved=True)
    path = Path(app.config["UPLOAD_FOLDER"]) / db.session.get(Resource, id).file.stored_name
    assert path.is_file()
    assert client.delete(f"/api/v1/resources/{id}", headers=auth()).status_code == 204
    assert not path.exists() and db.session.get(Resource, id).deleted_at
    assert client.get(f"/api/v1/resources/{id}", headers=auth("admin")).status_code == 404


@pytest.mark.parametrize(
    "name,data",
    [
        ("evil.exe", b"MZ"),
        ("fake.pdf", b"%PDF-not valid"),
        ("fake.docx", b"PKjunk"),
        ("../escape.pdf", b"%PDF-"),
        ("C:\\bad.pdf", b"%PDF-"),
        ("empty.pdf", b""),
    ],
)
def test_reject_bad_file(client, auth, name, data):
    response = client.post(
        "/api/v1/resources",
        headers=auth(),
        data={
            "title": "Tệp không hợp lệ",
            "description": "Mô tả đủ dài để kiểm tra",
            "subject_id": "1",
            "category_id": "1",
            "file": (io.BytesIO(data), name),
        },
    )
    assert response.status_code == 400
    assert db.session.scalar(db.select(db.func.count(Resource.id))) == 0


def test_missing_file_and_oversize(app, client, auth):
    data = {
        "title": "Thiếu tệp dữ liệu",
        "description": "Mô tả học liệu kiểm tra",
        "subject_id": "1",
        "category_id": "1",
    }
    assert client.post("/api/v1/resources", headers=auth(), data=data).status_code == 400
    app.config["MAX_FILE_SIZE"] = 10
    data["file"] = (io.BytesIO(b"%PDF-" + b"a" * 20), "big.pdf")
    response = client.post("/api/v1/resources", headers=auth(), data=data)
    assert response.status_code == 413 and response.json["error"]["code"] == 413


@pytest.mark.parametrize(
    "field,value",
    [("status", "approved"), ("owner_id", 4), ("download_count", 100), ("subject_id", 9999)],
)
def test_api_mass_assignment(client, auth, upload, field, value):
    id = upload()
    assert (
        client.patch(f"/api/v1/resources/{id}", headers=auth(), json={field: value}).status_code
        == 400
    )
    item = db.session.get(Resource, id)
    assert item.status == "pending" and item.owner_id == 1


def test_bookmark_idempotent_and_scope(client, auth, upload):
    id = upload(approved=True)
    token = auth()
    for _ in range(2):
        assert client.post(f"/api/v1/resources/{id}/bookmarks", headers=token).status_code == 204
    assert db.session.scalar(db.select(db.func.count(Bookmark.user_id))) == 1
    assert client.delete(f"/api/v1/resources/{id}/bookmarks", headers=token).status_code == 204
    assert db.session.scalar(db.select(db.func.count(Bookmark.user_id))) == 0


def test_comments_escape_permissions(client, auth, upload):
    id = upload(approved=True)
    response = client.post(
        f"/api/v1/resources/{id}/comments",
        headers=auth(),
        json={"body": "<script>alert(1)</script>"},
    )
    cid = response.json["data"]["id"]
    html = client.get(f"/resources/{id}").get_data(as_text=True)
    assert "&lt;script&gt;" in html and "<script>alert" not in html
    assert client.delete(f"/api/v1/comments/{cid}", headers=auth("other")).status_code == 403
    assert client.delete(f"/api/v1/comments/{cid}", headers=auth("moderator")).status_code == 204
    assert db.session.get(Comment, cid).is_hidden
    assert client.get(f"/api/v1/resources/{id}/comments").json["meta"]["total"] == 0


def test_dashboard_matches_downloads(client, auth, upload):
    id = upload(approved=True)
    client.get(f"/resources/{id}/download")
    client.post(f"/api/v1/resources/{id}/bookmarks", headers=auth())
    stats, statuses, popular = dashboard(db.session.get(User, 1))
    assert stats["Lượt tải"] == stats["Học liệu"] == stats["Đã lưu"] == 1
    assert statuses == {"approved": 1} and popular[0][1] == 1


def test_missing_physical_file_not_counted(app, client, upload):
    id = upload(approved=True)
    (Path(app.config["UPLOAD_FOLDER"]) / db.session.get(Resource, id).file.stored_name).unlink()
    assert client.get(f"/resources/{id}/download").status_code == 404
    assert db.session.scalar(db.select(db.func.count(Download.id))) == 0


def test_pagination_filters_private_and_no_leaks(client, upload):
    upload(approved=True, title="Flask alpha tài liệu")
    upload(approved=True, title="Flask beta tài liệu")
    upload(title="Private Flask")
    response = client.get("/api/v1/resources?per_page=1&page=2&q=Flask&subject_id=1&type=pdf")
    assert response.json["meta"] == {"page": 2, "per_page": 1, "total": 2, "pages": 2}
    assert len(response.json["data"]) == 1
    text = response.get_data(as_text=True)
    for private in ("stored_name", "password_hash", "email", "storage/", "Private Flask"):
        assert private not in text
    assert client.get("/resources?q=Flask").status_code == 200
    assert client.get("/api/v1/resources?per_page=100").status_code == 400
    assert client.get("/api/v1/resources?subject_id=invalid").status_code == 400
