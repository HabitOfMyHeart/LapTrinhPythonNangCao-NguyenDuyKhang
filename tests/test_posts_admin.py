import pytest
from sqlalchemy.exc import IntegrityError, OperationalError

from app.extensions import db
from app.models import Comment, Post, Subject

POST = {
    "title": "Chia sẻ Flask",
    "body_source": "## Flask\n\n<script>alert(1)</script> **Học Python**",
    "subject_id": 1,
    "category_id": 1,
}


def test_long_unicode_post_mysql_capacity(client, auth):
    body = "🧑‍💻 Học Python tiếng Việt. " * 1000
    response = client.post("/api/v1/posts", headers=auth(), json={**POST, "body_source": body})
    assert response.status_code == 201
    assert response.json["data"]["body_source"] == body.strip()


def test_api_post_crud_xss_owner(client, auth):
    response = client.post("/api/v1/posts", headers=auth(), json=POST)
    assert response.status_code == 201
    id = response.json["data"]["id"]
    assert "<script>" not in response.json["data"]["body_html"]
    assert "<strong>Học Python</strong>" in response.json["data"]["body_html"]
    assert (
        client.patch(
            f"/api/v1/posts/{id}", headers=auth("other"), json={"title": "Sửa trái phép"}
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/posts/{id}", headers=auth(), json={"title": "Tiêu đề mới"}
        ).status_code
        == 200
    )
    assert client.get("/api/v1/posts?q=Tiêu").json["meta"]["total"] == 1
    assert client.delete(f"/api/v1/posts/{id}", headers=auth("moderator")).status_code == 403
    assert client.delete(f"/api/v1/posts/{id}", headers=auth()).status_code == 204
    assert client.get(f"/api/v1/posts/{id}").status_code == 404


def test_private_post_not_exposed(client, auth):
    id = client.post("/api/v1/posts", headers=auth(), json={**POST, "is_published": False}).json[
        "data"
    ]["id"]
    assert client.get(f"/posts/{id}").status_code == 404
    assert client.get(f"/api/v1/posts/{id}", headers=auth("other")).status_code == 404
    assert client.get(f"/api/v1/posts/{id}", headers=auth()).status_code == 200
    assert client.get("/api/v1/posts").json["meta"]["total"] == 0


@pytest.mark.parametrize(
    "data",
    [
        [],
        {"title": "x"},
        {**POST, "is_published": "false"},
        {**POST, "author_id": 4},
        {**POST, "subject_id": True},
    ],
)
def test_invalid_post_payload(client, auth, data):
    assert client.post("/api/v1/posts", headers=auth(), json=data).status_code == 400


def test_html_post_crud_comments(client, login):
    login()
    response = client.post("/posts/new", data={**POST, "is_published": "y"})
    assert response.status_code == 302
    item = db.session.scalar(db.select(Post))
    assert client.get(response.location).status_code == 200
    assert (
        client.post(f"/posts/{item.id}/comments", data={"body": "Bài viết hữu ích"}).status_code
        == 302
    )
    assert client.get(f"/posts/{item.id}/edit").status_code == 200
    assert (
        client.post(
            f"/posts/{item.id}/edit",
            data={**POST, "title": "Nội dung cập nhật", "is_published": "y"},
        ).status_code
        == 302
    )
    assert client.post(f"/posts/{item.id}/delete").status_code == 302
    assert db.session.scalar(db.select(db.func.count(Comment.id))) == 0


def test_taxonomy_crud_duplicate_in_use(client, login, upload):
    login("admin")
    assert (
        client.post(
            "/admin/taxonomy/subjects/new", data={"name": "Môn mới", "description": "Kiểm thử"}
        ).status_code
        == 302
    )
    item = db.session.scalar(db.select(Subject).where(Subject.name == "Môn mới"))
    assert (
        client.post(
            "/admin/taxonomy/subjects/new", data={"name": "Môn mới", "description": ""}
        ).status_code
        == 409
    )
    assert (
        client.post(
            f"/admin/taxonomy/subjects/{item.id}/edit", data={"name": "Môn sửa", "description": ""}
        ).status_code
        == 302
    )
    assert client.post(f"/admin/taxonomy/subjects/{item.id}/delete").status_code == 302
    upload()
    assert client.post("/admin/taxonomy/subjects/1/delete").status_code == 409


@pytest.mark.parametrize("username,status", [("student", 403), ("moderator", 403), ("admin", 200)])
def test_admin_only_pages(client, login, username, status):
    login(username)
    assert client.get("/admin/users").status_code == status
    assert client.get("/admin/network").status_code == status
    assert client.get("/admin/taxonomy/subjects").status_code == status


def test_comment_exactly_one_target_constraint():
    db.session.add(Comment(user_id=1, body="Invalid no target"))
    # PyMySQL maps MySQL CHECK violation 3819 to OperationalError;
    # SQLite maps the same constraint violation to IntegrityError.
    with pytest.raises((IntegrityError, OperationalError)) as error:
        db.session.commit()
    assert "ck_comments_one_target" in str(error.value)
    db.session.rollback()


def test_html_resource_workflow(client, login):
    from app.cli import sample_file

    login()
    file = sample_file("HTML upload", "Nội dung kiểm thử biểu mẫu upload thực.", "docx")
    response = client.post(
        "/resources/new",
        data={
            "title": "Học liệu từ HTML",
            "description": "Mô tả nội dung HTML đầy đủ",
            "subject_id": 1,
            "category_id": 1,
            "tags": "html",
            "file": (file.stream, file.filename),
        },
    )
    assert response.status_code == 302
    path = response.location
    assert client.get(path).status_code == 200
    assert client.get(path + "/edit").status_code == 200
    assert (
        client.post(
            path + "/edit",
            data={
                "title": "Học liệu HTML đã sửa",
                "description": "Mô tả nội dung HTML đầy đủ",
                "subject_id": 1,
                "category_id": 1,
                "tags": "html, python",
            },
        ).status_code
        == 302
    )
    id = int(path.rsplit("/", 1)[1])
    client.post("/auth/logout")
    login("moderator")
    assert (
        client.post(f"/admin/moderation/{id}", data={"action": "approve", "reason": ""}).status_code
        == 302
    )
    client.post("/auth/logout")
    login()
    assert client.post(path + "/bookmark", data={"enabled": "1"}).status_code == 302
    assert (
        client.post(path + "/comments", data={"body": "Đã kiểm thử thành công"}).status_code == 302
    )
    assert client.get("/resources/bookmarks").status_code == 200
    assert client.post(path + "/delete").status_code == 302


def test_all_main_pages_and_json_errors(client, login):
    for path in ["/", "/resources", "/posts", "/auth/login", "/auth/register", "/auth/forgot"]:
        assert client.get(path).status_code == 200, path
    assert client.get("/not-found").status_code == 404
    assert client.get("/api/v1/not-found").json["error"]["code"] == 404
    assert client.get("/api/v1/health").json["data"]["status"] == "ok"
    login("admin")
    for path in [
        "/dashboard",
        "/auth/profile",
        "/auth/password",
        "/resources/mine",
        "/resources/new",
        "/posts/mine",
        "/posts/new",
        "/admin/moderation",
        "/admin/logs",
        "/admin/users",
        "/admin/users/1",
        "/admin/taxonomy/categories",
        "/admin/taxonomy/subjects/new",
    ]:
        assert client.get(path).status_code == 200, path
