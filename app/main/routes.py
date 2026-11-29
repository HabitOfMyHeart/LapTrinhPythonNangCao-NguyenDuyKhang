from io import BytesIO

from flask import (
    Blueprint,
    abort,
    current_app,
    redirect,
    render_template,
    send_file,
    send_from_directory,
    url_for,
)
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Comment, Post, Resource, Subject
from ..services.analytics import count
from ..services.analytics import dashboard as dashboard_data
from ..services.content import resource_query

bp = Blueprint("main", __name__)


@bp.get("/favicon.ico")
def favicon():
    return send_from_directory(current_app.static_folder, "favicon.svg", mimetype="image/svg+xml")


@bp.get("/")
def index():
    return render_template(
        "main/home.html",
        resources=db.session.scalars(resource_query({}).limit(6)).all(),
        subjects=db.session.scalars(db.select(Subject).order_by(Subject.name)).all(),
        stats={
            "Học liệu công khai": count(
                Resource, Resource.status == "approved", Resource.deleted_at.is_(None)
            ),
            "Môn học": count(Subject),
            "Bài chia sẻ": count(Post, Post.is_published.is_(True)),
        },
    )


@bp.get("/dashboard")
@login_required
def dashboard():
    stats, statuses, popular = dashboard_data(current_user)
    posts = db.session.scalars(
        db.select(Post)
        .where(Post.author_id == current_user.id)
        .order_by(Post.created_at.desc())
        .limit(5)
    ).all()
    return render_template(
        "main/dashboard.html", stats=stats, statuses=statuses, popular=popular, posts=posts
    )


@bp.get("/dashboard/report.<format>")
@login_required
def dashboard_report(format):
    if format not in {"csv", "png"}:
        abort(404)
    from ..services.reports import report_csv, report_png

    stats, statuses, popular = dashboard_data(current_user)
    scope = "Toàn hệ thống" if current_user.is_moderator else "Học liệu của tôi"
    if format == "csv":
        content = report_csv(stats, statuses, popular, scope)
        mimetype = "text/csv"
    else:
        content = report_png(statuses, popular, scope)
        mimetype = "image/png"
    return send_file(
        BytesIO(content), mimetype=mimetype, as_attachment=True,
        download_name=f"techhub-thong-ke.{format}", max_age=0,
    )


@bp.post("/comments/<int:id>/hide")
@login_required
def hide_comment(id):
    comment = db.get_or_404(Comment, id)
    if comment.user_id != current_user.id and not current_user.is_moderator:
        abort(403)
    comment.is_hidden = True
    db.session.commit()
    return redirect(
        url_for("resources.detail", id=comment.resource_id)
        if comment.resource_id
        else url_for("posts.detail", id=comment.post_id)
    )
