from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..forms import CommentForm, ModerationForm, ResourceForm
from ..models import Bookmark, Category, Comment, Download, ModerationLog, Resource, Subject
from ..services import resources as service
from ..services.content import populate_choices, resource_query, validate_content
from ..services.policy import can_edit, check_edit, check_read

bp = Blueprint("resources", __name__, url_prefix="/resources")


@bp.get("")
def index():
    pagination = db.paginate(
        resource_query(request.args),
        per_page=current_app.config["PER_PAGE"],
        max_per_page=50,
        error_out=False,
    )
    return render_template(
        "resources/list.html",
        title="Khám phá học liệu",
        pagination=pagination,
        subjects=db.session.scalars(db.select(Subject)).all(),
        categories=db.session.scalars(db.select(Category)).all(),
    )


@bp.get("/mine")
@login_required
def mine():
    stmt = resource_query(request.args, public=False).where(Resource.owner_id == current_user.id)
    if request.args.get("status"):
        stmt = stmt.where(Resource.status == request.args["status"])
    return render_template(
        "resources/list.html",
        title="Học liệu của tôi",
        personal=True,
        pagination=db.paginate(stmt, per_page=9, error_out=False),
    )


@bp.get("/bookmarks")
@login_required
def bookmarks():
    stmt = resource_query(request.args).join(Bookmark).where(Bookmark.user_id == current_user.id)
    return render_template(
        "resources/list.html",
        title="Học liệu đã lưu",
        personal=True,
        pagination=db.paginate(stmt, per_page=9, error_out=False),
    )


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = ResourceForm()
    populate_choices(form)
    if form.validate_on_submit():
        data = validate_content(
            {
                key: form[key].data
                for key in ("title", "description", "subject_id", "category_id", "tags")
            },
            resource=True,
        )
        item = service.create_resource(data, form.file.data, current_user)
        flash("Đã gửi học liệu vào hàng chờ kiểm duyệt.", "success")
        return redirect(url_for("resources.detail", id=item.id))
    return render_template(
        "form.html",
        title="Chia sẻ học liệu mới",
        form=form,
        eyebrow="CHIA SẺ TRI THỨC",
        note="Học liệu chỉ công khai sau khi được duyệt. Mỗi học liệu gồm một tệp; muốn đổi tệp, hãy xóa và tạo học liệu mới.",
        form_intro_eyebrow="THÔNG TIN HỌC LIỆU",
        form_intro_note="Mô tả càng rõ, người học càng dễ tìm thấy và sử dụng học liệu của bạn.",
    )


@bp.route("/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit(id):
    item = db.get_or_404(Resource, id)
    check_read(item, current_user)
    check_edit(item, current_user)
    form = ResourceForm(obj=item)
    del form.file
    populate_choices(form)
    if request.method == "GET":
        form.tags.data = ", ".join(t.name for t in item.tags)
    if form.validate_on_submit():
        data = validate_content(
            {
                key: form[key].data
                for key in ("title", "description", "subject_id", "category_id", "tags")
            },
            resource=True,
        )
        service.edit_resource(item, data, current_user)
        flash("Đã cập nhật và gửi duyệt lại.", "success")
        return redirect(url_for("resources.detail", id=id))
    return render_template(
        "form.html",
        title="Chỉnh sửa học liệu",
        form=form,
        eyebrow="CẬP NHẬT HỌC LIỆU",
        note="Mỗi lần sửa, học liệu sẽ quay về trạng thái chờ duyệt.",
        form_intro_eyebrow="THÔNG TIN HỌC LIỆU",
        form_intro_note="Kiểm tra lại tiêu đề, mô tả và thẻ chủ đề để học liệu đến đúng người học.",
    )


@bp.get("/<int:id>")
def detail(id):
    item = db.get_or_404(Resource, id)
    check_read(item, current_user)
    saved = (
        current_user.is_authenticated
        and db.session.get(Bookmark, (current_user.id, id)) is not None
    )
    comments = db.paginate(
        db.select(Comment)
        .where(Comment.resource_id == id, Comment.is_hidden.is_(False))
        .order_by(Comment.created_at.desc()),
        per_page=10,
        error_out=False,
    )
    history = []
    if current_user.is_authenticated and (
        item.owner_id == current_user.id or current_user.is_moderator
    ):
        history = db.session.scalars(
            db.select(ModerationLog)
            .where(ModerationLog.resource_id == id)
            .order_by(ModerationLog.created_at.desc())
            .limit(30)
        ).all()
    count = db.session.scalar(
        db.select(db.func.count(Download.id)).where(Download.resource_id == id)
    )
    auto_screen = None
    moderation_form = ModerationForm()
    if current_user.is_authenticated and current_user.is_moderator:
        from wtforms.fields.choices import SelectChoice

        from ..ai.moderation import screen_text

        auto_screen = screen_text(f"{item.title}\n{item.description}")
        status_choices = {
            "pending": [
                SelectChoice("approve", "Phê duyệt"),
                SelectChoice("reject", "Từ chối"),
            ],
            "approved": [SelectChoice("hide", "Ẩn học liệu")],
            "hidden": [SelectChoice("restore", "Khôi phục công khai")],
        }
        if item.status in status_choices:
            moderation_form.action.choices = status_choices[item.status]
    return render_template(
        "resources/detail.html",
        item=item,
        saved=saved,
        comment_form=CommentForm(),
        comments=comments,
        history=history,
        can_edit=can_edit(item, current_user),
        moderation_form=moderation_form,
        download_count=count,
        auto_screen=auto_screen,
    )


@bp.post("/<int:id>/delete")
@login_required
def delete(id):
    service.delete_resource(db.get_or_404(Resource, id), current_user)
    flash("Đã xóa học liệu và tệp lưu trữ.", "success")
    return redirect(url_for("resources.mine"))


@bp.get("/<int:id>/download")
def download(id):
    return service.download(db.get_or_404(Resource, id), current_user)


@bp.post("/<int:id>/bookmark")
@login_required
def bookmark(id):
    service.bookmark(db.get_or_404(Resource, id), current_user, request.form.get("enabled") == "1")
    return redirect(url_for("resources.detail", id=id))


@bp.post("/<int:id>/comments")
@login_required
def comment(id):
    form = CommentForm()
    if not form.validate_on_submit():
        abort(400, description="Bình luận không hợp lệ.")
    service.add_comment(db.get_or_404(Resource, id), current_user, form.body.data)
    return redirect(url_for("resources.detail", id=id))
