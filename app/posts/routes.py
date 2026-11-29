from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..forms import CommentForm, PostForm
from ..models import Comment, Post
from ..services.content import (
    populate_choices,
    post_query,
    render_markdown,
    unique_slug,
    validate_content,
)
from ..services.policy import can_edit, check_edit
from ..services.resources import add_comment

bp = Blueprint("posts", __name__, url_prefix="/posts")


@bp.get("")
def index():
    return render_template(
        "posts/list.html",
        title="Góc chia sẻ kiến thức",
        pagination=db.paginate(post_query(request.args), per_page=9, error_out=False),
    )


@bp.get("/mine")
@login_required
def mine():
    stmt = db.select(Post).where(Post.author_id == current_user.id).order_by(Post.created_at.desc())
    return render_template(
        "posts/list.html",
        title="Bài viết của tôi",
        pagination=db.paginate(stmt, per_page=9, error_out=False),
    )


@bp.route("/new", methods=["GET", "POST"])
@bp.route("/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit(id=None):
    item = db.get_or_404(Post, id) if id else None
    if item:
        check_edit(item, current_user)
    form = PostForm(obj=item)
    populate_choices(form)
    if form.validate_on_submit():
        data = validate_content(
            {
                key: form[key].data
                for key in ("title", "body_source", "subject_id", "category_id", "is_published")
            }
        )
        if not item:
            item = Post(author_id=current_user.id, slug=unique_slug(data["title"]))
            db.session.add(item)
        for key, value in data.items():
            setattr(item, key, value)
        item.body_html = render_markdown(item.body_source)
        db.session.commit()
        flash("Đã lưu bài viết.", "success")
        return redirect(url_for("posts.detail", id=item.id))
    return render_template(
        "form.html",
        title="Chỉnh sửa bài viết" if item else "Viết bài chia sẻ",
        form=form,
        eyebrow="GÓC CHIA SẺ",
        form_intro_eyebrow="NỘI DUNG BÀI VIẾT",
        form_intro_note="Tiêu đề rõ ràng, mở bài ngắn gọn và chia đoạn đều đặn giúp bài viết dễ đọc hơn.",
    )


@bp.get("/<int:id>")
def detail(id):
    item = db.get_or_404(Post, id)
    if not item.is_published and not can_edit(item, current_user):
        abort(404)
    comments = db.paginate(
        db.select(Comment)
        .where(Comment.post_id == id, Comment.is_hidden.is_(False))
        .order_by(Comment.created_at.desc()),
        per_page=10,
        error_out=False,
    )
    return render_template(
        "posts/detail.html",
        item=item,
        can_edit=can_edit(item, current_user),
        comments=comments,
        comment_form=CommentForm(),
    )


@bp.post("/<int:id>/delete")
@login_required
def delete(id):
    item = db.get_or_404(Post, id)
    check_edit(item, current_user)
    db.session.execute(db.delete(Comment).where(Comment.post_id == id))
    db.session.delete(item)
    db.session.commit()
    return redirect(url_for("posts.mine"))


@bp.post("/<int:id>/comments")
@login_required
def comment(id):
    form = CommentForm()
    if not form.validate_on_submit():
        abort(400)
    add_comment(db.get_or_404(Post, id), current_user, form.body.data)
    return redirect(url_for("posts.detail", id=id))
