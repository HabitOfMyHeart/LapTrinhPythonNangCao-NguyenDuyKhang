from flask import abort, request, send_file

from ..extensions import db
from ..models import Bookmark, Comment, Download, ModerationLog, Resource, utcnow
from .content import assign_tags, unique_slug
from .policy import check_edit, check_read
from .storage import file_path, save_file


def create_resource(data, upload, user):
    tags = data.pop("tags", "")
    resource = Resource(**data, owner_id=user.id, slug=unique_slug(data["title"]), status="pending")
    assign_tags(resource, tags)
    file = save_file(upload)
    resource.file = file
    try:
        db.session.add(resource)
        db.session.commit()
    except Exception:
        db.session.rollback()
        file_path(file).unlink(missing_ok=True)
        raise
    return resource


def edit_resource(resource, data, user):
    check_edit(resource, user)
    if resource.deleted_at:
        abort(404)
    if resource.status == "hidden" and not user.is_admin:
        abort(403, description="Học liệu đã bị ẩn. Liên hệ quản trị viên.")
    if "tags" in data:
        assign_tags(resource, data.pop("tags"))
    for key, value in data.items():
        setattr(resource, key, value)
    resource.status = "pending"
    resource.approved_by = None
    resource.approved_at = None
    resource.rejection_reason = ""
    from ..ai.indexing import remove_index

    remove_index(resource.id)
    db.session.add(
        ModerationLog(
            resource_id=resource.id,
            moderator_id=user.id,
            action="resubmit",
            reason="Sửa nội dung, gửi duyệt lại.",
        )
    )
    db.session.commit()
    return resource


def delete_resource(resource, user):
    check_edit(resource, user)
    if resource.deleted_at:
        abort(404)
    resource.deleted_at = utcnow()
    resource.status = "hidden"
    from ..ai.indexing import remove_index

    remove_index(resource.id)
    db.session.add(
        ModerationLog(
            resource_id=resource.id,
            moderator_id=user.id,
            action="delete",
            reason="Xóa mềm; giữ metadata phục vụ audit.",
        )
    )
    db.session.commit()
    file_path(resource.file).unlink(missing_ok=True)


def moderate(resource, action, reason, user):
    if not user.is_moderator:
        abort(403)
    if resource.deleted_at:
        abort(404)
    transitions = {
        "approve": ("pending", "approved"),
        "reject": ("pending", "rejected"),
        "hide": ("approved", "hidden"),
        "restore": ("hidden", "approved"),
    }
    if action not in transitions:
        abort(400, description="Quyết định không hợp lệ.")
    old, new = transitions[action]
    if resource.status != old:
        abort(409, description="Trạng thái đã thay đổi; vui lòng tải lại.")
    if (
        not isinstance(reason, str)
        or len(reason) > 1000
        or (action not in ("approve", "restore") and not reason.strip())
    ):
        abort(400, description="Vui lòng nhập lý do (tối đa 1000 ký tự).")
    resource.status = new
    resource.rejection_reason = reason.strip() if action not in ("approve", "restore") else ""
    resource.approved_by = user.id if new == "approved" else None
    resource.approved_at = utcnow() if new == "approved" else None
    from ..ai.indexing import remove_index, safe_index_resource

    if new != "approved":
        remove_index(resource.id)
    db.session.add(
        ModerationLog(
            resource_id=resource.id, moderator_id=user.id, action=action, reason=reason.strip()
        )
    )
    db.session.commit()
    if new == "approved":
        safe_index_resource(resource)
    return resource


def download(resource, user):
    check_read(resource, user)
    path = file_path(resource.file)
    if not path.is_file():
        abort(404, description="Tệp không còn trên máy chủ.")
    response = send_file(
        path,
        as_attachment=True,
        download_name=resource.file.original_name,
        mimetype=resource.file.mime_type,
        conditional=False,
    )
    if request.method == "GET" and response.status_code == 200:
        db.session.add(
            Download(
                user_id=user.id if user and user.is_authenticated else None,
                resource_id=resource.id,
                resource_file_id=resource.file.id,
            )
        )
        db.session.commit()
    return response


def bookmark(resource, user, enabled):
    check_read(resource, user)
    if resource.status != "approved":
        abort(400, description="Chỉ lưu học liệu công khai.")
    existing = db.session.get(Bookmark, (user.id, resource.id))
    if enabled and not existing:
        db.session.add(Bookmark(user_id=user.id, resource_id=resource.id))
    elif not enabled and existing:
        db.session.delete(existing)
    db.session.commit()


def add_comment(target, user, body):
    if isinstance(target, Resource):
        check_read(target, user)
        if target.status != "approved":
            abort(400, description="Chỉ bình luận trên học liệu công khai.")
        fields = {"resource_id": target.id}
    else:
        if not target.is_published:
            abort(404)
        fields = {"post_id": target.id}
    if not isinstance(body, str) or not 1 <= len(body.strip()) <= 2000:
        abort(400, description="Bình luận cần từ 1 đến 2000 ký tự.")
    from ..ai.moderation import screen_text

    verdict = screen_text(body)
    if not verdict.allowed:
        abort(
            400,
            description=f"Bình luận bị bộ lọc tự động từ chối ({verdict.label}): {verdict.reason}",
        )
    comment = Comment(user_id=user.id, body=body.strip(), **fields)
    db.session.add(comment)
    db.session.commit()
    return comment
