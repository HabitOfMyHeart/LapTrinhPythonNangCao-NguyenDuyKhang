import io
import json
import secrets
from pathlib import Path

import click
from werkzeug.datastructures import FileStorage

from .extensions import db
from .models import Category, Post, Resource, Role, Subject, User
from .services.content import render_markdown, slugify, unique_slug
from .services.resources import create_resource, moderate

TOPICS = [
    (
        "Python nâng cao",
        "Tổng quan Flask và Application Factory",
        "Flask tổ chức ứng dụng bằng Application Factory. Hàm create_app khởi tạo extensions và đăng ký Blueprint. Mỗi Blueprint quản lý một nhóm chức năng độc lập.",
    ),
    (
        "Cơ sở dữ liệu",
        "Thiết kế cơ sở dữ liệu quan hệ",
        "Khóa chính định danh duy nhất một bản ghi. Khóa ngoại bảo đảm toàn vẹn tham chiếu. Quan hệ nhiều nhiều được biểu diễn bằng bảng liên kết có khóa chính ghép.",
    ),
    (
        "Lập trình Web",
        "Biểu mẫu an toàn với Flask-WTF",
        "CSRF token bảo vệ các biểu mẫu thay đổi trạng thái. Validation phía máy chủ kiểm tra dữ liệu trước khi lưu. Jinja2 tự động escape văn bản hiển thị.",
    ),
    (
        "Mạng máy tính",
        "HTTP REST API và JSON",
        "HTTP GET đọc dữ liệu, POST tạo mới, PATCH cập nhật một phần và DELETE xóa. JSON biểu diễn dữ liệu trao đổi. Bearer token phải có hạn dùng và khả năng thu hồi.",
    ),
    (
        "Python nâng cao",
        "Xử lý tệp và kiểm tra định dạng",
        "Tên tệp được sinh ngẫu nhiên khi lưu. PDF cần kiểm tra cấu trúc. DOCX và PPTX là gói ZIP theo chuẩn Open XML. Không lưu học liệu riêng tư trong thư mục static.",
    ),
    (
        "Cơ sở dữ liệu",
        "SQLAlchemy và migration",
        "SQLAlchemy ánh xạ đối tượng Python sang bảng quan hệ. Alembic quản lý lịch sử thay đổi schema. Migration giúp môi trường phát triển và triển khai sử dụng cùng cấu trúc.",
    ),
    (
        "Lập trình Web",
        "Quản lý phiên đăng nhập",
        "Flask-Login quản lý trạng thái đăng nhập bằng session. Mật khẩu được băm bằng Werkzeug. Kiểm tra quyền phải thực hiện ở server cho từng thao tác.",
    ),
    (
        "Mạng máy tính",
        "SMTP và khôi phục mật khẩu",
        "Flask-Mail hỗ trợ gửi email qua SMTP. Token ký bằng itsdangerous hết hạn sau một khoảng thời gian và bị vô hiệu sau khi mật khẩu thay đổi.",
    ),
    (
        "Python nâng cao",
        "Kiểm thử ứng dụng với pytest",
        "Pytest dùng fixture chuẩn bị dữ liệu thử độc lập. Flask test client thực hiện HTTP trong tiến trình. Kiểm thử MySQL bổ sung bằng chứng tương thích database thực.",
    ),
    (
        "Lập trình Web",
        "Jinja2 và kế thừa template",
        "Template base cung cấp bố cục chung. Macro tái sử dụng thành phần. Các trang con mở rộng block nội dung và sử dụng vòng lặp để hiển thị dữ liệu từ database.",
    ),
    (
        "Cơ sở dữ liệu",
        "Transaction và toàn vẹn dữ liệu",
        "Transaction gom nhiều thao tác thành một đơn vị. Commit ghi nhận thay đổi, rollback hủy thay đổi chưa commit. Unique constraint chặn dữ liệu trùng ở mức database.",
    ),
    (
        "Mạng máy tính",
        "Socket và kiểm tra dịch vụ",
        "Socket tạo kết nối TCP đến địa chỉ cấu hình. Timeout giới hạn thời gian chờ. Chức năng kiểm tra kết nối chỉ dành cho quản trị viên và không nhận host tùy ý từ người dùng.",
    ),
]


def sample_file(title, text, extension):
    output = io.BytesIO()
    if extension == "pdf":
        import textwrap

        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.pdfgen import canvas

        font = Path("C:/Windows/Fonts/arial.ttf")
        if font.exists():
            pdfmetrics.registerFont(TTFont("DemoArial", str(font)))
        pdf = canvas.Canvas(output)
        pdf.setFont("DemoArial" if font.exists() else "Helvetica", 12)
        y = 790
        for line in [title, "", *textwrap.wrap(text, 75)]:
            pdf.drawString(45, y, line)
            y -= 22
        pdf.save()
    elif extension == "docx":
        from docx import Document

        doc = Document()
        doc.add_heading(title, 0)
        doc.add_paragraph(text)
        doc.save(output)
    else:
        from pptx import Presentation

        ppt = Presentation()
        slide = ppt.slides.add_slide(ppt.slide_layouts[1])
        slide.shapes.title.text = title
        slide.placeholders[1].text = text
        ppt.save(output)
    output.seek(0)
    return FileStorage(output, filename="hoc-lieu." + extension)


def ensure_roles():
    for name in ("user", "moderator", "admin"):
        if not db.session.scalar(db.select(Role).where(Role.name == name)):
            db.session.add(Role(name=name))
    db.session.commit()


def register_cli(app):
    @app.cli.command("create-admin")
    @click.option("--username", prompt=True)
    @click.option("--email", prompt=True)
    @click.password_option()
    def create_admin(username, email, password):
        import re

        from email_validator import validate_email

        if not re.fullmatch(r"[a-zA-Z0-9_]{3,40}", username) or not 10 <= len(password) <= 128:
            raise click.ClickException("Username 3–40 ký tự; mật khẩu 10–128 ký tự.")
        email = validate_email(email, check_deliverability=False).normalized.lower()
        ensure_roles()
        if db.session.scalar(db.select(User).where(User.username == username.lower())):
            raise click.ClickException("Tài khoản đã tồn tại, không ghi đè.")
        user = User(
            username=username.lower(),
            email=email,
            full_name=username,
            role=db.session.scalar(db.select(Role).where(Role.name == "admin")),
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo("Đã tạo admin.")

    @app.cli.command("seed-demo")
    @click.option(
        "--reset-passwords",
        is_flag=True,
        help="Cấp lại mật khẩu ngẫu nhiên cho 3 tài khoản demo và ghi đè .local/demo_accounts.json.",
    )
    def seed_demo(reset_passwords):
        ensure_roles()
        credentials = {}
        users = {}
        for role, name in [
            ("admin", "admin_demo"),
            ("moderator", "moderator_demo"),
            ("user", "student_demo"),
        ]:
            user = db.session.scalar(db.select(User).where(User.username == name))
            if not user:
                password = secrets.token_urlsafe(16)
                user = User(
                    username=name,
                    email=name + "@example.com",
                    full_name={
                        "admin": "Quản trị TechHub",
                        "moderator": "Người kiểm duyệt",
                        "user": "Sinh viên TechHub",
                    }[role],
                    role=db.session.scalar(db.select(Role).where(Role.name == role)),
                )
                user.set_password(password)
                db.session.add(user)
                credentials[name] = password
            elif reset_passwords:
                password = secrets.token_urlsafe(16)
                user.set_password(password)
                credentials[name] = password
            users[role] = user
        db.session.commit()
        if credentials:
            path = Path(
                app.config.get(
                    "DEMO_CREDENTIALS_FILE",
                    Path(app.root_path).parent / ".local/demo_accounts.json",
                )
            )
            path.parent.mkdir(parents=True, exist_ok=True)
            existing = {}
            if path.exists() and not reset_passwords:
                existing = json.loads(path.read_text(encoding="utf-8"))
            # Khóa luôn là username; bỏ khóa cũ không còn dùng để tránh file sai lệch.
            existing.update(credentials)
            path.write_text(json.dumps(existing, indent=2, sort_keys=True), encoding="utf-8")
            click.echo("Tài khoản demo được lưu tại .local/demo_accounts.json (không đóng gói).")
        for name in ["Python nâng cao", "Cơ sở dữ liệu", "Lập trình Web", "Mạng máy tính"]:
            if not db.session.scalar(db.select(Subject).where(Subject.name == name)):
                db.session.add(
                    Subject(name=name, slug=slugify(name), description="Học liệu thực hành " + name)
                )
        for name in ["Bài giảng", "Thực hành", "Ôn tập"]:
            if not db.session.scalar(db.select(Category).where(Category.name == name)):
                db.session.add(Category(name=name, slug=slugify(name)))
        db.session.commit()
        category = db.session.scalar(db.select(Category).where(Category.name == "Bài giảng"))
        for index, (subject_name, title, text) in enumerate(TOPICS):
            subject = db.session.scalar(db.select(Subject).where(Subject.name == subject_name))
            if not db.session.scalar(db.select(Resource).where(Resource.title == title)):
                resource = create_resource(
                    dict(
                        title=title,
                        description=text,
                        subject_id=subject.id,
                        category_id=category.id,
                        tags="python, học tập",
                    ),
                    sample_file(title, text, ["pdf", "docx", "pptx"][index % 3]),
                    users["user"],
                )
                moderate(resource, "approve", "Học liệu demo tự biên soạn.", users["moderator"])
            if index < 4 and not db.session.scalar(db.select(Post).where(Post.title == title)):
                body = (
                    "## Kiến thức trọng tâm\n\n"
                    + text
                    + "\n\n## Thực hành\n\nHãy áp dụng khái niệm này trong TechHub Learning và kiểm tra kết quả bằng pytest."
                )
                db.session.add(
                    Post(
                        title=title,
                        slug=unique_slug(title),
                        body_source=body,
                        body_html=render_markdown(body),
                        author_id=users["user"].id,
                        subject_id=subject.id,
                        category_id=category.id,
                        is_published=True,
                    )
                )
        db.session.commit()
        click.echo(
            "Seed hoàn tất: không tạo lại bản ghi đã có. 12 học liệu tự biên soạn, 4 bài viết."
        )

    @app.cli.command("mail-demo")
    @click.argument("username")
    def mail_demo(username):
        from .services.email import send_reset

        user = db.session.scalar(db.select(User).where(User.username == username))
        if not user:
            raise click.ClickException("Không tìm thấy tài khoản.")
        send_reset(user)
