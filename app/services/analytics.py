from ..extensions import db
from ..models import Bookmark, Download, ModerationLog, Post, Resource, Subject, User


def count(model, *conditions):
    return db.session.scalar(db.select(db.func.count()).select_from(model).where(*conditions))


def dashboard(user):
    scope = [Resource.deleted_at.is_(None)]
    if not user.is_moderator:
        scope.append(Resource.owner_id == user.id)
    by_status = dict(
        db.session.execute(
            db.select(Resource.status, db.func.count(Resource.id))
            .where(*scope)
            .group_by(Resource.status)
        ).all()
    )
    downloads = db.session.scalar(
        db.select(db.func.count(Download.id)).join(Resource).where(*scope)
    )
    result = {
        "Học liệu": sum(by_status.values()),
        "Chờ duyệt": by_status.get("pending", 0),
        "Lượt tải": downloads,
        "Đã lưu": count(Bookmark, Bookmark.user_id == user.id),
    }
    if user.is_moderator:
        result["Đã phê duyệt"] = count(ModerationLog, ModerationLog.action == "approve")
        result["Đã từ chối"] = count(ModerationLog, ModerationLog.action == "reject")
    if user.is_admin:
        result["Tài khoản"] = count(User)
        result["Bài viết"] = count(Post)
    popular = db.session.execute(
        db.select(Subject.name, db.func.count(Resource.id))
        .join(Resource)
        .where(*scope)
        .group_by(Subject.id, Subject.name)
        .order_by(db.func.count(Resource.id).desc())
        .limit(5)
    ).all()
    return result, by_status, popular
