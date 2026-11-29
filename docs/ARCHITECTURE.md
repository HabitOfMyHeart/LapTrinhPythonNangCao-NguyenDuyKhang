# Kiến trúc

```mermaid
flowchart LR
 Browser[Browser: HTML/CSRF/session] --> Web[main/auth/posts/resources/admin]
 Client[requests: HTTP/JSON/Bearer] --> API[api/v1]
 Web --> Services[Policy / Content / Resources / Email / Analytics / Reports]
 API --> Services
 Services --> ORM[SQLAlchemy models]
 ORM --> MYSQL[(MySQL 8)]
 Services --> Storage[storage/uploads ngoài static]
 Services --> Mail[Flask-Mail console / SMTP]
 Services --> Export[CSV UTF-8 / PNG Matplotlib Agg]
```

`create_app(config)` nạp .env, khởi tạo db/migrate/login/csrf/mail và đăng ký Blueprint; không tạo schema lúc import. Dùng migration qua CLI. Config test có thể thay URI và thư mục upload.

- `auth`: session, form đăng ký/hồ sơ/password, token reset ký itsdangerous.
- `resources`: HTML upload/detail/edit/delete/download/bookmark/comment.
- `posts`: Markdown source + HTML sanitize, CRUD theo owner/admin.
- `admin`: queue/decision/logs, quản lý users/roles, taxonomy, TCP check.
- `api`: Bearer-only, JSON shape, pagination và dữ liệu allowlist. Không dùng cookie để ghi API nên được miễn CSRF riêng blueprint.
- `main`: trang chủ/dashboard, ẩn comment; route tải `/dashboard/report.csv` và `.png`.
- `ai`: chunk/extract/index/BM25, quota, OpenRouter free-only và demo; HTML login+CSRF, API Bearer qua `/api/v1/ai/ask`. Consent và kiểm nguồn public trước/sau provider. Xem AI_RAG.md; không dùng embeddings.
- `services`: nghiệp vụ dùng chung HTML/API; policy không phụ thuộc việc ẩn nút. `reports.py` nhận dữ liệu thuần và render CSV/PNG; `formatting.py` đổi UTC sang `Asia/Ho_Chi_Minh`.

Resource create: validate metadata → validate bytes → ghi file UUID → commit metadata; nếu commit lỗi xóa file vừa tạo. Resource delete: commit soft-delete → unlink bytes; nếu unlink lỗi dữ liệu vẫn bị chặn tải (cần quản trị dọn file mồ côi). Không có distributed transaction giữa filesystem/MySQL.

Moderation đọc row lock `FOR UPDATE`, kiểm tra transition hiện tại, đổi trạng thái và ghi audit cùng commit. Sửa resource quay pending, xóa approval metadata. Soft-delete loại khỏi mọi query. Bookmark PK ghép chặn trùng; trường hợp hai request đồng thời có thể trả 409 do unique constraint.

Jinja kế thừa `base.html`, macro forms/pagination/comments/cards. Asset local + CSP; autoescape văn bản, chỉ `body_html` đã bleach được đánh dấu safe. Error HTML/JSON 400/401/403/404/409/413/500 không trả traceback.

Biểu đồ Chart.js lấy query thật theo scope: User chỉ tài liệu mình; Moderator/Admin toàn bộ tài liệu chưa xóa. `downloads` vẫn giữ log tài liệu đã xóa, nhưng dashboard chỉ đếm tài liệu chưa xóa (nhất quán với scope thống kê).

Xuất báo cáo dùng lại đúng `dashboard()` thay vì query riêng: CSV ghi BOM UTF-8, thời điểm Việt Nam và vô hiệu hóa công thức spreadsheet; PNG vẽ hai biểu đồ thanh bằng `Figure`/`Agg` trong khóa render, không cần display server. Cả hai trả attachment, `no-store`; không có `user_id` từ query làm đổi phạm vi.

Phạm vi demo: single-process app, tìm chuỗi SQL LIKE, file local. Chưa có antivirus/OCR, rate limiter phân tán, backup tự động, queue mail hay deployment Internet.
