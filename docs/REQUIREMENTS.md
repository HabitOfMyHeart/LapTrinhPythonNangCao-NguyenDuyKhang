# Yêu cầu và trạng thái

Trạng thái kiểm chứng chi tiết ở TEST_RESULTS; điều kiện nộp cá nhân ở RUBRIC_CHECKLIST.

| Yêu cầu | Nguồn | Hiện thực | Minh chứng |
|---|---|---|---|
| Đăng ký/đăng nhập | Mẫu GV | auth Blueprint, hash, session | test_auth |
| CRUD | Mẫu GV | Posts, resources, taxonomy | test_posts_admin/resource |
| Tìm kiếm/phân trang | Mẫu GV | SQL query + HTML/API paging | test_pagination, ảnh list |
| Jinja2 | Mẫu GV | base + macro + trang con | browser screenshots |
| Flask-WTF | Mẫu GV | form + validator + CSRF | test_csrf, HTML workflow |
| SQLAlchemy | Mẫu GV | 16 bảng (14 core+2 AI) + MySQL8 | 3 migrations, db check, pytest MySQL |
| Flask-Mail | Mẫu GV | signed reset + console/SMTP config | capture/token tests; SMTP live chưa xác minh |
| Network/API/JSON | Mẫu GV | REST Bearer + requests + TCP check | http-client.json |
| Báo cáo 5–10 trang/đúng bố cục | Mẫu GV | Dùng chính DOCX gốc | report/VALIDATION.md |
| Roles, approval, file protection | Đặc tả TechHub | policy/service dùng chung | permissions/upload/moderation tests |
| Dashboard thật, bookmark/comment | Đặc tả TechHub | ORM aggregate, unique/comment CHECK | dashboard/comments tests |
| Xuất thống kê CSV/PNG | Bổ sung 30/10 từ BTTH Chương5–6 | Matplotlib Agg, CSV UTF-8, đúng phạm vi quyền | 8 ca test_reports; report-exports.json |
| Hiển thị giờ Việt Nam | Bổ sung 30/10 từ BTTH Chương8 | UTC trong DB, `zoneinfo` Asia/Ho_Chi_Minh | test_vietnam_time; filter `vntime` |
| >=25 test tự động | Mục tiêu nội bộ | Bộ pytest SQLite/MySQL | JUnit XML, không gán số test cho GV |
| AI RAG | Tùy chọn, bổ sung theo yêu cầu user | DONE: BM25/OpenRouter free, demo có nhãn, consent/quota/index scope; câu hỏi chung có nhãn **Ngoài học liệu** | 60 ca AI + eval12 câu + live HTTP general |

P0 và AI đã được kiểm chứng: 146 test mỗi backend,26 kiểm tra HTTP core,60 ca AI,8 ca CSV/PNG và17 ca giao diện/thư viện nằm trong146 test, OpenRouter live200 và câu hỏi chung có nhãn general; xem TEST_RESULTS. P1 có TCP admin/audit/revoke/ẩn comment; report-violation/đổi email chưa triển khai. AI dùng BM25, không embeddings/semantic/OCR/memory. Báo cáo có DOCX/PDF thật, còn placeholder cá nhân/chờ duyệt đề tài.
