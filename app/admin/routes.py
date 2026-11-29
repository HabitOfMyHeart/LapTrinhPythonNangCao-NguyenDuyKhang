import socket

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy.engine import make_url
from wtforms.fields.choices import SelectChoice

from ..extensions import db
from ..forms import ModerationForm, TaxonomyForm, UserAdminForm
from ..models import Category, ModerationLog, Resource, Role, Subject, User
from ..services.content import slugify
from ..services.policy import require_role
from ..services.resources import moderate

bp = Blueprint("admin", __name__, url_prefix="/admin")

ROLE_LABELS = {
    "user": "Thành viên",
    "moderator": "Kiểm duyệt viên",
    "admin": "Quản trị viên",
}


@bp.get("/moderation")
@require_role("moderator")
def queue():
    stmt = (
        db.select(Resource)
        .where(Resource.status == "pending", Resource.deleted_at.is_(None))
        .order_by(Resource.created_at)
    )
    return render_template(
        "resources/list.html",
        title="Hàng chờ kiểm duyệt",
        personal=True,
        pagination=db.paginate(stmt, per_page=9, error_out=False),
    )


@bp.post("/moderation/<int:id>")
@require_role("moderator")
def decision(id):
    from werkzeug.exceptions import HTTPException

    form = ModerationForm()
    if not form.validate_on_submit():
        flash("Quyết định kiểm duyệt không hợp lệ.", "error")
        return redirect(url_for("resources.detail", id=id))
    # Lock the row: two moderators cannot both approve an outdated state.
    item = db.session.scalar(db.select(Resource).where(Resource.id == id).with_for_update())
    if not item:
        abort(404)
    try:
        moderate(item, form.action.data, form.reason.data, current_user)
    except HTTPException as exc:
        if exc.code in (400, 409):
            db.session.rollback()
            flash(exc.description, "error")
            return redirect(url_for("resources.detail", id=id))
        raise
    flash("Đã lưu quyết định kiểm duyệt.", "success")
    if form.action.data in ("hide", "restore"):
        return redirect(url_for("resources.detail", id=id))
    return redirect(url_for("admin.queue"))


@bp.get("/logs")
@require_role("moderator")
def logs():
    return render_template(
        "admin/logs.html",
        pagination=db.paginate(
            db.select(ModerationLog).order_by(ModerationLog.created_at.desc()),
            per_page=20,
            error_out=False,
        ),
    )


@bp.get("/users")
@require_role("admin")
def users():
    return render_template(
        "admin/users.html",
        pagination=db.paginate(db.select(User).order_by(User.id), per_page=15, error_out=False),
    )


@bp.route("/users/<int:id>", methods=["GET", "POST"])
@require_role("admin")
def edit_user(id):
    user = db.get_or_404(User, id)
    form = UserAdminForm(obj=user)
    form.role_id.choices = [
        SelectChoice(str(x.id), ROLE_LABELS.get(x.name, x.name))
        for x in db.session.scalars(db.select(Role))
    ]
    if form.validate_on_submit():
        if user.id == current_user.id:
            abort(400, description="Không tự đổi quyền/khóa tài khoản quản trị đang đăng nhập.")
        user.role_id = form.role_id.data
        user.active = form.active.data
        user.session_version += 1
        db.session.commit()
        return redirect(url_for("admin.users"))
    return render_template(
        "form.html",
        title="Tài khoản: " + user.username,
        form=form,
        eyebrow="QUẢN TRỊ THÀNH VIÊN",
        note="Điều chỉnh vai trò và quyền truy cập của thành viên trong cộng đồng học tập.",
        form_intro_eyebrow="VAI TRÒ & TRẠNG THÁI",
        form_intro_note="Thay đổi có hiệu lực ngay sau khi lưu. Tài khoản đang đăng nhập không thể tự đổi quyền hoặc khóa chính mình.",
    )


def taxonomy_model(kind):
    if kind not in ("subjects", "categories"):
        abort(404)
    return Subject if kind == "subjects" else Category


@bp.get("/taxonomy/<kind>")
@require_role("admin")
def taxonomy(kind):
    model = taxonomy_model(kind)
    return render_template(
        "admin/taxonomy.html",
        kind=kind,
        pagination=db.paginate(db.select(model).order_by(model.name), per_page=15, error_out=False),
    )


@bp.route("/taxonomy/<kind>/new", methods=["GET", "POST"])
@bp.route("/taxonomy/<kind>/<int:id>/edit", methods=["GET", "POST"])
@require_role("admin")
def edit_taxonomy(kind, id=None):
    model = taxonomy_model(kind)
    item = db.get_or_404(model, id) if id else None
    form = TaxonomyForm(obj=item)
    if form.validate_on_submit():
        if not item:
            item = model()
            db.session.add(item)
        item.name = form.name.data.strip()
        item.slug = slugify(item.name)
        item.description = form.description.data.strip()
        db.session.commit()
        return redirect(url_for("admin.taxonomy", kind=kind))
    return render_template(
        "form.html",
        title="Môn học" if kind == "subjects" else "Chuyên mục",
        form=form,
        eyebrow="QUẢN TRỊ DANH MỤC",
        note="Tên ngắn gọn, rõ nghĩa giúp học liệu được phân loại và tìm thấy dễ dàng.",
        form_intro_eyebrow="THÔNG TIN MÔN HỌC" if kind == "subjects" else "THÔNG TIN CHUYÊN MỤC",
        form_intro_note="Dùng tên quen thuộc với người học; phần mô tả giúp phân biệt các nhóm nội dung.",
    )


@bp.post("/taxonomy/<kind>/<int:id>/delete")
@require_role("admin")
def delete_taxonomy(kind, id):
    db.session.delete(db.get_or_404(taxonomy_model(kind), id))
    db.session.commit()
    return redirect(url_for("admin.taxonomy", kind=kind))


@bp.route("/network", methods=["GET", "POST"])
@require_role("admin")
def network():
    results = []
    if request.method == "POST":
        url = make_url(current_app.config["SQLALCHEMY_DATABASE_URI"])
        targets = [("MySQL", url.host, url.port or 3306)]
        if current_app.config["MAIL_BACKEND"] == "smtp":
            targets.append(
                ("SMTP", current_app.config["MAIL_SERVER"], current_app.config["MAIL_PORT"])
            )
        for name, host, port in targets:
            try:
                with socket.create_connection((host, port), timeout=2):
                    results.append((name, "Kết nối TCP thành công"))
            except OSError:
                results.append((name, "Không kết nối được trong thời gian cho phép"))
    return render_template("admin/network.html", results=results)
