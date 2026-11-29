from functools import wraps

from flask import abort
from flask_login import current_user, login_required


def require_role(role):
    def decorate(fn):
        @wraps(fn)
        @login_required
        def wrapped(*args, **kwargs):
            if not (current_user.is_admin if role == "admin" else current_user.is_moderator):
                abort(403, description="Bạn không có quyền thực hiện thao tác này.")
            return fn(*args, **kwargs)

        return wrapped

    return decorate


def can_read(resource, user):
    return resource.deleted_at is None and (
        resource.status == "approved"
        or (
            user is not None
            and user.is_authenticated
            and (user.id == resource.owner_id or user.is_moderator)
        )
    )


def can_edit(item, user):
    owner = getattr(item, "owner_id", getattr(item, "author_id", None))
    return user is not None and user.is_authenticated and (owner == user.id or user.is_admin)


def check_read(resource, user):
    if not can_read(resource, user):
        abort(404, description="Không tìm thấy học liệu.")


def check_edit(item, user):
    if not can_edit(item, user):
        abort(403, description="Chỉ tác giả hoặc quản trị viên được sửa/xóa nội dung.")
