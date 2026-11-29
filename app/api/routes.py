import hashlib
import secrets
from datetime import timedelta

from flask import Blueprint, abort, g, jsonify, request

from ..extensions import db
from ..models import ApiToken, Category, Comment, Post, Resource, Subject, User, utcnow
from ..services import resources as service
from ..services.content import (
    post_query,
    render_markdown,
    resource_query,
    unique_slug,
    validate_content,
)
from ..services.policy import can_edit, check_edit, check_read

bp = Blueprint("api", __name__, url_prefix="/api/v1")


@bp.post("/ai/ask")
def ai_ask():
    from ..ai.errors import AIError
    from ..ai.service import answer

    user = require_user()
    data = payload()
    if set(data) - {"question", "provider", "consent"}:
        abort(400, description="JSON có trường không được phép.")
    try:
        return result(
            answer(
                data.get("question"),
                user.id,
                data.get("provider", "openrouter"),
                data.get("consent", False),
            )
        )
    except AIError as exc:
        abort(exc.status, description=exc.message)


@bp.before_request
def bearer_auth():
    g.api_user = None
    g.api_token = None
    header = request.headers.get("Authorization")
    if header:
        if not header.startswith("Bearer ") or len(header) > 256:
            abort(401, description="Bearer token không hợp lệ.")
        digest = hashlib.sha256(header[7:].encode()).hexdigest()
        token = db.session.scalar(db.select(ApiToken).where(ApiToken.token_hash == digest))
        if (
            not token
            or token.revoked_at
            or token.expires_at <= utcnow()
            or not token.user.active
            or token.session_version != token.user.session_version
        ):
            abort(401, description="Token hết hạn hoặc đã thu hồi.")
        g.api_user, g.api_token = token.user, token
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.endpoint != "api.tokens":
        require_user()


def require_user(moderator=False):
    if not g.api_user:
        abort(401, description="Cần Bearer token.")
    if moderator and not g.api_user.is_moderator:
        abort(403, description="Cần quyền kiểm duyệt.")
    return g.api_user


def payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, description="Cần JSON object.")
    return data


def result(data, status=200):
    return jsonify(data=data), status


def resource_json(item):
    return {
        "id": item.id,
        "title": item.title,
        "description": item.description,
        "status": item.status,
        "subject_id": item.subject_id,
        "category_id": item.category_id,
        "owner_id": item.owner_id,
        "tags": [x.name for x in item.tags],
        "created_at": item.created_at.isoformat() + "Z",
        "file": {
            "name": item.file.original_name,
            "type": item.file.extension,
            "size_bytes": item.file.size_bytes,
        },
        "download_url": f"/api/v1/resources/{item.id}/download",
    }


def post_json(item):
    return {
        "id": item.id,
        "title": item.title,
        "body_source": item.body_source,
        "body_html": item.body_html,
        "author_id": item.author_id,
        "subject_id": item.subject_id,
        "category_id": item.category_id,
        "is_published": item.is_published,
    }


def page(stmt, serialize):
    try:
        number, size = int(request.args.get("page", 1)), int(request.args.get("per_page", 9))
        if number < 1 or not 1 <= size <= 50:
            raise ValueError()
    except ValueError:
        abort(400, description="page >= 1, per_page từ 1 đến 50.")
    pagination = db.paginate(stmt, page=number, per_page=size, error_out=False)
    return jsonify(
        data=[serialize(x) for x in pagination.items],
        meta={
            "page": number,
            "per_page": size,
            "total": pagination.total,
            "pages": pagination.pages,
        },
    )


@bp.get("/health")
def health():
    db.session.execute(db.text("SELECT 1"))
    return result({"status": "ok", "database": db.engine.dialect.name})


@bp.post("/auth/tokens")
def tokens():
    data = payload()
    if set(data) != {"username", "password"} or not all(isinstance(v, str) for v in data.values()):
        abort(400, description="Cần username và password dạng chuỗi.")
    if len(data["username"]) > 40 or len(data["password"]) > 128:
        abort(400)
    user = db.session.scalar(
        db.select(User).where(User.username == data["username"].strip().lower())
    )
    if not user or not user.active or not user.check_password(data["password"]):
        abort(401, description="Sai thông tin đăng nhập.")
    value = secrets.token_urlsafe(32)
    token = ApiToken(
        user_id=user.id,
        token_hash=hashlib.sha256(value.encode()).hexdigest(),
        expires_at=utcnow() + timedelta(hours=1),
        session_version=user.session_version,
    )
    db.session.add(token)
    db.session.commit()
    return result({"token": value, "token_type": "Bearer", "expires_in": 3600}, 201)


@bp.delete("/auth/tokens/current")
def revoke():
    g.api_token.revoked_at = utcnow()
    db.session.commit()
    return "", 204


@bp.get("/me")
def me():
    user = require_user()
    return result(
        {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role.name,
        }
    )


@bp.get("/subjects")
@bp.get("/categories")
def taxonomy():
    model = Subject if request.path.endswith("/subjects") else Category
    return page(
        db.select(model).order_by(model.name),
        lambda x: {"id": x.id, "name": x.name, "slug": x.slug},
    )


@bp.route("/posts", methods=["GET", "POST"])
def posts():
    if request.method == "GET":
        return page(post_query(request.args), post_json)
    data = validate_content(payload())
    item = Post(
        **data,
        author_id=g.api_user.id,
        slug=unique_slug(data["title"]),
        body_html=render_markdown(data["body_source"]),
    )
    db.session.add(item)
    db.session.commit()
    return result(post_json(item), 201)


@bp.route("/posts/<int:id>", methods=["GET", "PATCH", "DELETE"])
def post(id):
    item = db.get_or_404(Post, id)
    if request.method == "GET":
        if not item.is_published and not can_edit(item, g.api_user):
            abort(404)
        return result(post_json(item))
    check_edit(item, g.api_user)
    if request.method == "DELETE":
        db.session.execute(db.delete(Comment).where(Comment.post_id == id))
        db.session.delete(item)
        db.session.commit()
        return "", 204
    data = validate_content(payload(), partial=True)
    for key, value in data.items():
        setattr(item, key, value)
    item.body_html = render_markdown(item.body_source)
    db.session.commit()
    return result(post_json(item))


@bp.route("/resources", methods=["GET", "POST"])
def resources():
    if request.method == "GET":
        return page(resource_query(request.args), resource_json)
    data = validate_content(request.form.to_dict(), resource=True)
    item = service.create_resource(data, request.files.get("file"), g.api_user)
    return result(resource_json(item), 201)


@bp.route("/resources/<int:id>", methods=["GET", "PATCH", "DELETE"])
def resource(id):
    item = db.get_or_404(Resource, id)
    check_read(item, g.api_user)
    if request.method == "GET":
        return result(resource_json(item))
    if request.method == "DELETE":
        service.delete_resource(item, g.api_user)
        return "", 204
    data = validate_content(payload(), resource=True, partial=True)
    return result(resource_json(service.edit_resource(item, data, g.api_user)))


@bp.get("/resources/<int:id>/download")
def download(id):
    return service.download(db.get_or_404(Resource, id), g.api_user)


@bp.route("/resources/<int:id>/bookmarks", methods=["POST", "DELETE"])
def bookmarks(id):
    service.bookmark(db.get_or_404(Resource, id), g.api_user, request.method == "POST")
    return "", 204


@bp.route("/resources/<int:id>/comments", methods=["GET", "POST"])
def comments(id):
    item = db.get_or_404(Resource, id)
    check_read(item, g.api_user)
    if item.status != "approved":
        abort(404)
    if request.method == "GET":
        return page(
            db.select(Comment)
            .where(Comment.resource_id == id, Comment.is_hidden.is_(False))
            .order_by(Comment.created_at.desc()),
            lambda c: {
                "id": c.id,
                "body": c.body,
                "author": c.author.username,
                "created_at": c.created_at.isoformat() + "Z",
            },
        )
    data = payload()
    if set(data) != {"body"}:
        abort(400)
    comment = service.add_comment(item, g.api_user, data["body"])
    return result({"id": comment.id, "body": comment.body}, 201)


@bp.delete("/comments/<int:id>")
def hide_comment(id):
    item = db.get_or_404(Comment, id)
    if item.user_id != g.api_user.id and not g.api_user.is_moderator:
        abort(403)
    item.is_hidden = True
    db.session.commit()
    return "", 204


@bp.get("/moderation/pending")
def pending():
    require_user(moderator=True)
    return page(
        db.select(Resource)
        .where(Resource.status == "pending", Resource.deleted_at.is_(None))
        .order_by(Resource.created_at),
        resource_json,
    )


@bp.post("/moderation/<int:id>/<action>")
def moderate(id, action):
    user = require_user(moderator=True)
    data = payload()
    if set(data) - {"reason"}:
        abort(400)
    item = db.session.scalar(db.select(Resource).where(Resource.id == id).with_for_update())
    if not item:
        abort(404)
    return result(resource_json(service.moderate(item, action, data.get("reason", ""), user)))
