import re
from urllib.parse import urlsplit

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import or_

from ..extensions import db
from ..forms import (
    ChangePasswordForm,
    LoginForm,
    PasswordForm,
    ProfileForm,
    RegisterForm,
    ResetRequestForm,
)
from ..models import Post, Resource, Role, User
from ..services.email import send_reset, verify_reset

bp = Blueprint("auth", __name__, url_prefix="/auth")


AUTH_FLOW_PREFIXES = ("/auth/login", "/auth/logout", "/auth/register", "/auth/forgot", "/auth/reset")


def _safe_next(raw):
    value = (raw or "").strip()
    if not value or not value.startswith("/") or value.startswith("//") or "\\" in value:
        return ""
    parsed = urlsplit(value)
    if parsed.scheme or parsed.netloc or any(parsed.path.startswith(p) for p in AUTH_FLOW_PREFIXES):
        return ""
    return value


def _logout_target(raw):
    next_url = _safe_next(raw)
    if not next_url:
        return url_for("main.index")
    path = urlsplit(next_url).path
    res_match = re.fullmatch(r"/resources/(\d+)", path)
    if res_match:
        item = db.session.get(Resource, int(res_match.group(1)))
        if item and (item.deleted_at is not None or item.status != "approved"):
            return url_for("auth.login", next=next_url)
    post_match = re.fullmatch(r"/posts/(\d+)", path)
    if post_match:
        post = db.session.get(Post, int(post_match.group(1)))
        if post and not post.is_published:
            return url_for("auth.login", next=next_url)
    return next_url


@bp.route("/register", methods=["GET", "POST"])
def register():
    form = RegisterForm()
    next_url = _safe_next(request.form.get("next") or request.args.get("next"))
    if form.validate_on_submit():
        username, email = form.username.data.strip().lower(), form.email.data.strip().lower()
        if db.session.scalar(
            db.select(User).where(or_(User.username == username, User.email == email))
        ):
            form.username.errors.append("Tên đăng nhập hoặc email đã được sử dụng.")
        else:
            role = db.session.scalar(db.select(Role).where(Role.name == "user"))
            user = User(username=username, email=email, role=role, full_name=username)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            flash("Tạo tài khoản thành công. Hãy đăng nhập.", "success")
            return redirect(
                url_for("auth.login", next=next_url) if next_url else url_for("auth.login")
            )
    return render_template(
        "form.html",
        title="Gia nhập TechHub",
        eyebrow="CÙNG NHAU HỌC TỐT HƠN",
        note="Tạo tài khoản để lưu học liệu, viết bài và theo dõi hành trình học tập của bạn.",
        form=form,
    )


@bp.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = db.session.scalar(
            db.select(User).where(User.username == form.username.data.strip().lower())
        )
        if user and user.active and user.check_password(form.password.data):
            session.clear()
            login_user(user)
            next_url = _safe_next(request.form.get("next") or request.args.get("next"))
            return redirect(next_url or url_for("main.dashboard"))
        form.password.errors.append("Thông tin đăng nhập không đúng hoặc tài khoản bị khóa.")
    return render_template(
        "form.html",
        title="Chào mừng trở lại",
        eyebrow="KHÔNG GIAN HỌC TẬP CỦA BẠN",
        note="Đăng nhập để tiếp tục lưu học liệu, viết bài và kết nối với cộng đồng.",
        form=form,
        login_page=True,
    )


@bp.post("/logout")
@login_required
def logout():
    target = _logout_target(request.form.get("next") or request.args.get("next"))
    logout_user()
    session.clear()
    return redirect(target)


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data.strip()
        current_user.bio = form.bio.data.strip()
        db.session.commit()
        flash("Đã lưu hồ sơ.", "success")
        return redirect(url_for("auth.profile"))
    return render_template(
        "form.html",
        title="Hồ sơ cá nhân",
        form=form,
        profile_page=True,
        note="Cập nhật tên hiển thị và giới thiệu để mọi người hiểu hơn về bạn.",
    )


@bp.route("/password", methods=["GET", "POST"])
@login_required
def password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if current_user.check_password(form.current_password.data):
            current_user.set_password(form.password.data)
            db.session.commit()
            logout_user()
            flash("Đã đổi mật khẩu. Vui lòng đăng nhập lại.", "success")
            return redirect(url_for("auth.login"))
        form.current_password.errors.append("Mật khẩu hiện tại không đúng.")
    return render_template(
        "form.html",
        title="Đổi mật khẩu",
        form=form,
        eyebrow="BẢO MẬT TÀI KHOẢN",
        note="Cập nhật mật khẩu định kỳ và không dùng lại mật khẩu ở nơi khác.",
        form_intro_eyebrow="MẬT KHẨU MỚI",
        form_intro_note="Mật khẩu mạnh giúp bảo vệ học liệu và hoạt động của bạn. Bạn sẽ đăng nhập lại sau khi đổi.",
    )


@bp.route("/forgot", methods=["GET", "POST"])
def forgot():
    form = ResetRequestForm()
    if form.validate_on_submit():
        user = db.session.scalar(
            db.select(User).where(
                User.email == form.email.data.strip().lower(), User.active.is_(True)
            )
        )
        if user:
            send_reset(user)
        flash(
            "Nếu email tồn tại, yêu cầu đã được xử lý. Chế độ console: xem cửa sổ máy chủ; SMTP: kiểm tra hộp thư.",
            "info",
        )
        return redirect(url_for("auth.login"))
    return render_template(
        "form.html",
        title="Khôi phục mật khẩu",
        form=form,
        eyebrow="KHÔI PHỤC TRUY CẬP",
        note="Chúng tôi sẽ gửi hướng dẫn an toàn nếu email khớp với một tài khoản đang hoạt động.",
        form_intro_eyebrow="EMAIL ĐÃ ĐĂNG KÝ",
        form_intro_note="Nhập email đã đăng ký; hướng dẫn đặt lại mật khẩu sẽ được gửi đến hộp thư của bạn.",
    )


@bp.route("/reset/<token>", methods=["GET", "POST"])
def reset(token):
    user = verify_reset(token)
    if not user:
        abort(400, description="Liên kết không hợp lệ, đã dùng hoặc đã hết hạn.")
    form = PasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash("Đã đặt lại mật khẩu. Các phiên đăng nhập và API token cũ hết hiệu lực.", "success")
        return redirect(url_for("auth.login"))
    return render_template(
        "form.html",
        title="Đặt mật khẩu mới",
        form=form,
        eyebrow="ĐẶT LẠI MẬT KHẨU",
        note="Tạo mật khẩu mới đủ mạnh để bảo vệ tài khoản và dữ liệu học tập của bạn.",
        form_intro_eyebrow="MẬT KHẨU MỚI",
        form_intro_note="Chọn mật khẩu mới tối thiểu 10 ký tự. Các phiên đăng nhập cũ sẽ hết hiệu lực.",
    )
