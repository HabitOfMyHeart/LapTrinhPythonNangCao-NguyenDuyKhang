from datetime import datetime, timezone

from flask_login import UserMixin
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Timestamp:
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class Role(db.Model):
    __tablename__ = "roles"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.String(200), default="")


class User(UserMixin, Timestamp, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)
    username = db.Column(db.String(40), unique=True, nullable=False)
    email = db.Column(db.String(254), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), default="", nullable=False)
    bio = db.Column(db.Text, default="", nullable=False)
    active = db.Column(db.Boolean, default=True, nullable=False)
    session_version = db.Column(db.Integer, default=0, nullable=False)
    role = db.relationship("Role")

    @property
    def is_active(self):
        return self.active

    @property
    def is_moderator(self):
        return self.role.name in ("moderator", "admin")

    @property
    def is_admin(self):
        return self.role.name == "admin"

    def get_id(self):
        return f"{self.id}:{self.session_version}"

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        self.session_version = (self.session_version or 0) + 1

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Taxonomy:
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    slug = db.Column(db.String(120), unique=True, nullable=False)
    description = db.Column(db.Text, default="", nullable=False)


class Subject(Taxonomy, db.Model):
    __tablename__ = "subjects"


class Category(Taxonomy, db.Model):
    __tablename__ = "categories"


class Post(Timestamp, db.Model):
    __tablename__ = "posts"
    id = db.Column(db.Integer, primary_key=True)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(240), unique=True, nullable=False)
    body_source = db.Column(db.Text().with_variant(MEDIUMTEXT(), "mysql"), nullable=False)
    body_html = db.Column(db.Text().with_variant(MEDIUMTEXT(), "mysql"), nullable=False)
    is_published = db.Column(db.Boolean, default=True, nullable=False, index=True)
    author = db.relationship("User")
    subject = db.relationship("Subject")
    category = db.relationship("Category")


resource_tags = db.Table(
    "resource_tags",
    db.Column(
        "resource_id",
        db.Integer,
        db.ForeignKey("resources.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column("tag_id", db.Integer, db.ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


class Resource(Timestamp, db.Model):
    __tablename__ = "resources"
    __table_args__ = (
        db.CheckConstraint("status IN ('pending','approved','rejected','hidden')", name="status"),
        db.Index("ix_resource_status_date", "status", "created_at"),
    )
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(240), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="pending", nullable=False)
    rejection_reason = db.Column(db.String(1000), default="", nullable=False)
    approved_at = db.Column(db.DateTime)
    approved_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    deleted_at = db.Column(db.DateTime, index=True)
    owner = db.relationship("User", foreign_keys=[owner_id])
    subject = db.relationship("Subject")
    category = db.relationship("Category")
    file = db.relationship(
        "ResourceFile", uselist=False, back_populates="resource", cascade="all, delete-orphan"
    )
    tags = db.relationship("Tag", secondary=resource_tags)


class ResourceFile(db.Model):
    __tablename__ = "resource_files"
    id = db.Column(db.Integer, primary_key=True)
    resource_id = db.Column(
        db.Integer, db.ForeignKey("resources.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    original_name = db.Column(db.String(255), nullable=False)
    stored_name = db.Column(db.String(80), unique=True, nullable=False)
    mime_type = db.Column(db.String(120), nullable=False)
    extension = db.Column(db.String(8), nullable=False, index=True)
    size_bytes = db.Column(db.Integer, nullable=False)
    checksum_sha256 = db.Column(db.String(64), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    resource = db.relationship("Resource", back_populates="file")


class Tag(db.Model):
    __tablename__ = "tags"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(40), unique=True, nullable=False)
    slug = db.Column(db.String(80), unique=True, nullable=False)


class Bookmark(db.Model):
    __tablename__ = "bookmarks"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    resource_id = db.Column(
        db.Integer, db.ForeignKey("resources.id", ondelete="CASCADE"), primary_key=True
    )
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class Comment(db.Model):
    __tablename__ = "comments"
    __table_args__ = (
        db.CheckConstraint("(post_id IS NULL) <> (resource_id IS NULL)", name="one_target"),
    )
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.id", ondelete="CASCADE"), index=True)
    resource_id = db.Column(
        db.Integer, db.ForeignKey("resources.id", ondelete="CASCADE"), index=True
    )
    body = db.Column(db.Text, nullable=False)
    is_hidden = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    author = db.relationship("User")


class Download(db.Model):
    __tablename__ = "downloads"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    resource_id = db.Column(db.Integer, db.ForeignKey("resources.id"), nullable=False, index=True)
    resource_file_id = db.Column(db.Integer, db.ForeignKey("resource_files.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class ModerationLog(db.Model):
    __tablename__ = "moderation_logs"
    id = db.Column(db.Integer, primary_key=True)
    moderator_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    resource_id = db.Column(db.Integer, db.ForeignKey("resources.id"), nullable=False, index=True)
    action = db.Column(db.String(30), nullable=False)
    reason = db.Column(db.String(1000), default="", nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    moderator = db.relationship("User")
    resource = db.relationship("Resource")


class ApiToken(db.Model):
    __tablename__ = "api_tokens"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_hash = db.Column(db.String(64), unique=True, nullable=False)
    session_version = db.Column(db.Integer, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    revoked_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    user = db.relationship("User")


class AiChunk(db.Model):
    __tablename__ = "ai_chunks"
    __table_args__ = (db.UniqueConstraint("resource_id", "position"),)
    id = db.Column(db.Integer, primary_key=True)
    resource_id = db.Column(
        db.Integer, db.ForeignKey("resources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position = db.Column(db.Integer, nullable=False)
    text = db.Column(db.Text, nullable=False)
    locator = db.Column(db.String(100), nullable=False)
    revision = db.Column(db.String(64), nullable=False)
    indexed_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class AiQuota(db.Model):
    """Daily counters only: no questions, answers, tokens or source text."""

    __tablename__ = "ai_quotas"
    key = db.Column(db.String(100), primary_key=True)
    calls = db.Column(db.Integer, default=0, nullable=False)
    last_called_at = db.Column(db.DateTime, nullable=False)
