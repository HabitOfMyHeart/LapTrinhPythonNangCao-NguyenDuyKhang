import re
import unicodedata
import uuid

import bleach
import markdown
from flask import abort
from sqlalchemy import func, or_
from wtforms.fields.choices import SelectChoice

from ..extensions import db
from ..models import Category, Download, Post, Resource, ResourceFile, Subject, Tag


def slugify(text):
    text = (
        unicodedata.normalize("NFKD", text.replace("đ", "d").replace("Đ", "D"))
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-") or "noi-dung"


def unique_slug(title):
    return slugify(title)[:190] + "-" + uuid.uuid4().hex[:12]


def render_markdown(text):
    return bleach.clean(
        markdown.markdown(text, extensions=["fenced_code", "tables"]),
        tags=[
            "p",
            "br",
            "h2",
            "h3",
            "h4",
            "strong",
            "em",
            "a",
            "ul",
            "ol",
            "li",
            "pre",
            "code",
            "blockquote",
            "table",
            "thead",
            "tbody",
            "tr",
            "td",
            "th",
            "hr",
        ],
        attributes={"a": ["href", "title"]},
        protocols=["https", "http", "mailto"],
        strip=True,
    )


def populate_choices(form):
    form.subject_id.choices = [
        SelectChoice(str(x.id), x.name)
        for x in db.session.scalars(db.select(Subject).order_by(Subject.name))
    ]
    form.category_id.choices = [
        SelectChoice(str(x.id), x.name)
        for x in db.session.scalars(db.select(Category).order_by(Category.name))
    ]


def validate_content(data, resource=False, partial=False):
    allowed = (
        {"title", "subject_id", "category_id", "description", "tags"}
        if resource
        else {"title", "subject_id", "category_id", "body_source", "is_published"}
    )
    if not isinstance(data, dict) or set(data) - allowed:
        abort(400, description="JSON có trường không được phép hoặc không phải object.")
    limits = (
        {"title": (3, 200), "description": (10, 10000)}
        if resource
        else {"title": (3, 200), "body_source": (10, 30000)}
    )
    result = {}
    for key, (minimum, maximum) in limits.items():
        if partial and key not in data:
            continue
        value = data.get(key)
        if not isinstance(value, str) or not minimum <= len(value.strip()) <= maximum:
            abort(400, description=f"{key}: độ dài phải từ {minimum} đến {maximum}.")
        result[key] = value.strip()
    for key, model in [("subject_id", Subject), ("category_id", Category)]:
        if partial and key not in data:
            continue
        value = data.get(key)
        if (
            isinstance(value, bool)
            or not str(value).isdigit()
            or not db.session.get(model, int(value))
        ):
            abort(400, description=f"{key} không hợp lệ.")
        result[key] = int(value)
    if not resource and "is_published" in data:
        if type(data["is_published"]) is not bool:
            abort(400, description="is_published phải là boolean.")
        result["is_published"] = data["is_published"]
    if resource and "tags" in data:
        if not isinstance(data["tags"], str) or len(data["tags"]) > 240:
            abort(400, description="tags phải là chuỗi tối đa 240 ký tự.")
        result["tags"] = data["tags"]
    return result


def assign_tags(resource, text):
    resource.tags = []
    names = list(dict.fromkeys(t.strip().lower() for t in text.split(",") if t.strip()))
    if len(names) > 8 or any(len(n) > 40 for n in names):
        abort(400, description="Tối đa 8 thẻ, mỗi thẻ 40 ký tự.")
    for name in names:
        tag = db.session.scalar(db.select(Tag).where(Tag.name == name))
        if not tag:
            tag = Tag(name=name, slug=unique_slug(name))
            db.session.add(tag)
        resource.tags.append(tag)


def resource_query(args, public=True):
    stmt = db.select(Resource).where(Resource.deleted_at.is_(None))
    if public:
        stmt = stmt.where(Resource.status == "approved")
    q = str(args.get("q", "")).strip()[:200]
    if q:
        stmt = stmt.where(
            or_(
                Resource.title.contains(q, autoescape=True),
                Resource.description.contains(q, autoescape=True),
            )
        )
    for key in ("subject_id", "category_id"):
        if args.get(key):
            try:
                stmt = stmt.where(getattr(Resource, key) == int(args[key]))
            except (ValueError, TypeError):
                abort(400, description="Bộ lọc không hợp lệ.")
    if args.get("type"):
        stmt = stmt.where(Resource.file.has(ResourceFile.extension == str(args["type"]).lower()))
    if args.get("tag"):
        stmt = stmt.where(Resource.tags.any(Tag.name == str(args["tag"]).lower()))
    if args.get("sort") == "downloads":
        count = (
            db.select(func.count(Download.id))
            .where(Download.resource_id == Resource.id)
            .correlate(Resource)
            .scalar_subquery()
        )
        stmt = stmt.order_by(count.desc())
    return stmt.order_by(Resource.created_at.desc(), Resource.id.desc())


def post_query(args):
    stmt = db.select(Post).where(Post.is_published.is_(True))
    q = str(args.get("q", "")).strip()[:200]
    if q:
        stmt = stmt.where(
            or_(
                Post.title.contains(q, autoescape=True),
                Post.body_source.contains(q, autoescape=True),
            )
        )
    for key in ("subject_id", "category_id"):
        if args.get(key):
            try:
                stmt = stmt.where(getattr(Post, key) == int(args[key]))
            except (ValueError, TypeError):
                abort(400, description="Bộ lọc không hợp lệ.")
    return stmt.order_by(Post.created_at.desc(), Post.id.desc())
