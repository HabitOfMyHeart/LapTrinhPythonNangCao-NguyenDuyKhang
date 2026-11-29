import os
from pathlib import Path

import pytest
from flask_migrate import upgrade
from sqlalchemy.engine import make_url
from werkzeug.security import generate_password_hash

from app import create_app
from app.cli import sample_file
from app.extensions import db
from app.models import Category, Role, Subject, User

PASSWORD = "Test-password-123!"
PASSWORD_HASH = generate_password_hash(PASSWORD)


@pytest.fixture(scope="session")
def app(tmp_path_factory):
    from dotenv import load_dotenv

    load_dotenv()
    uri = (
        os.environ.get("TEST_DATABASE_URL")
        if os.environ.get("RUN_MYSQL_TESTS") == "1"
        else "sqlite://"
    )
    if not uri:
        raise RuntimeError("Thiếu TEST_DATABASE_URL.")
    if uri != "sqlite://" and make_url(uri).database != "techhub_test":
        raise RuntimeError("Chỉ cho phép xóa dữ liệu fixture trong database techhub_test.")
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-only-not-runtime",
            "SQLALCHEMY_DATABASE_URI": uri,
            "WTF_CSRF_ENABLED": False,
            "UPLOAD_FOLDER": str(tmp_path_factory.mktemp("uploads")),
            "DEMO_CREDENTIALS_FILE": str(tmp_path_factory.mktemp("credentials") / "accounts.json"),
            "MAIL_SUPPRESS_SEND": True,
            "LLM_PROVIDER": "demo",
            "OPENROUTER_API_KEY": "unit-test-key-not-real",
            "OPENROUTER_MODEL": "openrouter/free",
            "AI_COOLDOWN_SECONDS": 0,
            "AI_USER_DAILY_LIMIT": 1000,
            "AI_GLOBAL_DAILY_LIMIT": 1000,
        }
    )
    with app.app_context():
        if uri.startswith("mysql"):
            upgrade(directory=str(Path(__file__).resolve().parents[1] / "migrations"))
        else:
            db.session.execute(db.text("PRAGMA foreign_keys=ON"))
            db.create_all()
    yield app
    with app.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture(autouse=True)
def database(app):
    with app.app_context():
        for table in reversed(db.metadata.sorted_tables):
            db.session.execute(table.delete())
        db.session.commit()
        for path in Path(app.config["UPLOAD_FOLDER"]).iterdir():
            path.unlink()
        for id, name in enumerate(["user", "moderator", "admin"], 1):
            db.session.add(Role(id=id, name=name))
        db.session.flush()
        for id, (name, role_id) in enumerate(
            [("student", 1), ("other", 1), ("moderator", 2), ("admin", 3)], 1
        ):
            db.session.add(
                User(
                    id=id,
                    username=name,
                    email=name + "@example.com",
                    full_name=name,
                    role_id=role_id,
                    password_hash=PASSWORD_HASH,
                    session_version=1,
                )
            )
        db.session.add(Subject(id=1, name="Python nâng cao", slug="python"))
        db.session.add(Category(id=1, name="Bài giảng", slug="bai-giang"))
        db.session.commit()
        yield
        db.session.rollback()
        app.config.update(
            WTF_CSRF_ENABLED=False,
            MAX_FILE_SIZE=10 * 1024 * 1024,
            RESET_MAX_AGE=1800,
            OPENROUTER_MODEL="openrouter/free",
            OPENROUTER_API_KEY="unit-test-key-not-real",
            AI_COOLDOWN_SECONDS=0,
            AI_USER_DAILY_LIMIT=1000,
            AI_GLOBAL_DAILY_LIMIT=1000,
        )


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth(client):
    def headers(username="student"):
        response = client.post(
            "/api/v1/auth/tokens", json={"username": username, "password": PASSWORD}
        )
        assert response.status_code == 201
        return {"Authorization": "Bearer " + response.json["data"]["token"]}

    return headers


@pytest.fixture
def upload(client, auth):
    def create(extension="pdf", approved=False, title="Tài liệu Python mẫu"):
        file = sample_file(
            title, "Flask sử dụng Application Factory và Blueprint để tổ chức ứng dụng.", extension
        )
        response = client.post(
            "/api/v1/resources",
            headers=auth(),
            data={
                "title": title,
                "description": "Tài liệu hướng dẫn Python và Flask nâng cao.",
                "subject_id": "1",
                "category_id": "1",
                "tags": "python, flask",
                "file": (file.stream, file.filename),
            },
        )
        assert response.status_code == 201, response.data
        id = response.json["data"]["id"]
        if approved:
            response = client.post(
                f"/api/v1/moderation/{id}/approve", headers=auth("moderator"), json={}
            )
            assert response.status_code == 200, response.data
        return id

    return create


@pytest.fixture
def login(client):
    def do(username="student"):
        response = client.post("/auth/login", data={"username": username, "password": PASSWORD})
        assert response.status_code == 302

    return do
