import json
from pathlib import Path

from app.extensions import db, mail
from app.models import Post, Resource, User


def test_seed_idempotent_real_files_and_passwords(app):
    runner = app.test_cli_runner()
    first = runner.invoke(args=["seed-demo"])
    assert first.exit_code == 0, first.output
    path = Path(app.config["DEMO_CREDENTIALS_FILE"])
    accounts = json.loads(path.read_text())
    assert len(accounts) == 3
    counts = {
        table.name: db.session.scalar(db.select(db.func.count()).select_from(table))
        for table in db.metadata.sorted_tables
    }
    assert counts["resources"] == 12 and counts["posts"] == 4
    files = list(Path(app.config["UPLOAD_FOLDER"]).iterdir())
    assert len(files) == 12 and {f.suffix for f in files} == {".pdf", ".docx", ".pptx"}
    user = db.session.scalar(db.select(User).where(User.username == "student_demo"))
    assert user.check_password(accounts["student_demo"])
    second = runner.invoke(args=["seed-demo"])
    assert second.exit_code == 0, second.output
    assert json.loads(path.read_text()) == accounts
    assert counts == {
        table.name: db.session.scalar(db.select(db.func.count()).select_from(table))
        for table in db.metadata.sorted_tables
    }
    assert len(list(Path(app.config["UPLOAD_FOLDER"]).iterdir())) == 12
    assert all(r.status == "approved" for r in db.session.scalars(db.select(Resource)))
    assert all(p.is_published for p in db.session.scalars(db.select(Post)))


def test_create_admin_cli_and_duplicate(app):
    runner = app.test_cli_runner()
    args = [
        "create-admin",
        "--username",
        "new_admin",
        "--email",
        "admin-new@example.com",
        "--password",
        "Strong-admin-password-123",
    ]
    assert runner.invoke(args=args).exit_code == 0
    user = db.session.scalar(db.select(User).where(User.username == "new_admin"))
    assert user.is_admin and user.check_password("Strong-admin-password-123")
    assert runner.invoke(args=args).exit_code != 0
    assert (
        runner.invoke(
            args=[
                "create-admin",
                "--username",
                "x",
                "--email",
                "a@example.com",
                "--password",
                "short",
            ]
        ).exit_code
        != 0
    )


def test_mail_demo_cli_capture(app):
    runner = app.test_cli_runner()
    with mail.record_messages() as messages:
        response = runner.invoke(args=["mail-demo", "student"])
    assert response.exit_code == 0 and len(messages) == 1
    assert "MAIL CONSOLE" in response.output
    assert runner.invoke(args=["mail-demo", "unknown"]).exit_code != 0
