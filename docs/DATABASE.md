# Cơ sở dữ liệu MySQL

UTF8MB4, InnoDB; timestamp UTC, UI cộng 7 giờ. Schema thực từ `flask db upgrade`; đối chiếu `flask db check`. `database/schema.sql` được xuất trực tiếp từ cả lịch sử Alembic, không phải DB dump chứa tài khoản.

| Bảng | Khóa / quan hệ | Nghiệp vụ |
|---|---|---|
| roles | PK id; unique name; 1–n users | user, moderator, admin |
| users | PK id; role_id FK; unique username/email | hash mật khẩu, active, session_version |
| subjects | PK id; unique name/slug | Môn học, admin CRUD |
| categories | PK id; unique name/slug | Chuyên mục, admin CRUD |
| posts | author/subject/category FK; unique slug | source Markdown, HTML sạch, published |
| resources | owner/subject/category/approved_by FK | trạng thái, reason, deleted_at; index status+created_at |
| resource_files | resource_id unique FK; stored_name unique | 1–1 resource, tên gốc, UUID, MIME/size/SHA256 |
| tags | unique name/slug | Tên thẻ chuẩn hóa |
| resource_tags | PK ghép resource_id/tag_id | N–N, cascade khi xóa vật lý |
| bookmarks | PK ghép user_id/resource_id | Không có bookmark trùng |
| comments | user FK, post hoặc resource FK | CHECK đúng một đích, is_hidden |
| downloads | user nullable, resource/file FK | Log lần server phục vụ download |
| moderation_logs | moderator/resource FK | approve/reject/hide/resubmit/delete, lý do, thời gian |
| api_tokens | user FK; hash unique | expires_at, revoked_at, session_version |
| ai_chunks | resource FK; unique(resource_id,position) | Chunk public, locator, revision, indexed_at |
| ai_quotas | PK scope/ngày | Count/last_called_at; không lưu hội thoại |

16 bảng nghiệp vụ (14 core + 2 AI), thêm `alembic_version` do migration quản lý. Thực thể resource_file chỉ có stored_name (đường dẫn tương đối dưới cấu hình upload), không lưu đường dẫn tuyệt đối. Tags slug thêm suffix UUID để các tên có dấu khác nhau không đụng slug ASCII. Resource/post slug duy nhất bằng suffix ngẫu nhiên; URL web dùng id để không bị đổi khi sửa title.

Post body dùng MEDIUMTEXT trên MySQL (variant Text ở SQLite test), tránh vượt 64KB khi nội dung Unicode 30.000 ký tự. Description resource <=10.000 ký tự. Index FK phục vụ join; search hiện là contains/LIKE, không tuyên bố full-text.

## Chính sách xóa

- Resource soft-delete + xóa tệp, giữ metadata và download/audit. File/tags/bookmarks không bị public query trả về sau xóa.
- Post hard-delete cùng comments; không có file hay audit liên quan.
- User chỉ khóa, không có route xóa vật lý; tránh mất tác giả/audit.
- Subject/category đang được dùng bị FK chặn, handler trả 409. Không cascade xóa học liệu khi xóa môn học.
- Association resource_tags/bookmarks CASCADE khi có xóa vật lý phù hợp. Download user FK SET NULL.
- Comment CHECK `(post_id IS NULL) <> (resource_id IS NULL)` được kiểm thử trên SQLite và MySQL; PyMySQL báo mã 3819 dưới lớp OperationalError khi vi phạm.

## Seed và DB test

`flask seed-demo` idempotent theo tên/title, không ghi đè mật khẩu hiện có. Sinh 3 vai trò/tài khoản; 4 môn, 3 chuyên mục; 12 học liệu bằng reportlab/python-docx/python-pptx và 4 bài viết tự biên soạn. Không sao chép nội dung sách. Tài khoản bổ sung và soft-delete phát sinh trong demo là dữ liệu kiểm chứng, không thay đổi số học liệu public seed.

Instance local ở `.local/mysql-data`, MySQL80 sẵn có không bị sửa. Database `techhub_test` tách biệt; fixture chạy migration và chỉ xóa dữ liệu test, không drop schema runtime.
