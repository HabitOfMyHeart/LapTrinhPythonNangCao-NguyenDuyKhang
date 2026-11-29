# Kịch bản demo 5–8 phút

Chuẩn bị: chạy `scripts/run.ps1`, mở `.local/demo_accounts.json` riêng trên máy, chuẩn bị PDF/DOCX/PPTX của mình. 3 browser profile/incognito nếu demo đồng thời role. Không chiếu .env/mật khẩu.

| Thời lượng | Thao tác | Minh chứng |
|---|---|---|
| 0:00–0:45 | Giới thiệu đề tài, trang chủ, thư viện 12 học liệu, page2, tìm Flask | CLO2: template/search/pagination |
| 0:45–1:30 | Đăng ký tài khoản thường, login, sửa hồ sơ | Flask-WTF, CSRF, hash |
| 1:30–2:40 | Student upload tệp, pending; guest đoán URL thấy404; moderator approve | Nghiệp vụ riêng, phân quyền server |
| 2:40–3:30 | Guest tìm/tải; student bookmark/comment; sửa approved trở lại pending | CRUD, download log, policy thống nhất |
| 3:30–4:15 | Tạo bài Markdown, sửa/xóa; admin mở môn học/users/dashboard; tải CSV và PNG, mở hai tệp | Dữ liệu thật từ MySQL, biểu đồ; CSV đúng phạm vi, PNG do Matplotlib tạo |
| 4:15–5:00 | Quên mật khẩu console, dùng link, dùng lại báo lỗi | Flask-Mail local, token hạn dùng, không nói đã gửi SMTP |
| 5:00–6:15 | Chạy `scripts/demo_http_client.py`, status GET/POST/PATCH/DELETE; admin TCP check | CLO3 HTTP/JSON/Bearer/TCP |
| 6:15–7:00 | Mở ERD, factory/service, kết quả pytest MySQL | CLO4/5, module/transaction/constraint |
| 7:00–8:00 | Trợ lý AI: hỏi CSRF, tick consent; model free + dẫn nguồn; phân biệt demo; nêu giới hạn | OpenRouter live đã gọi200, free model thay đổi; quota/lỗi báo rõ, không fallback paid |

## Câu hỏi vấn đáp

- **Vì sao factory/Blueprint?** Tách nhóm route, tái sử dụng service, cấu hình độc lập cho test/runtime.
- **Session khác token?** Browser gửi cookie kèm CSRF; API dùng Bearer explicit, không xác thực bằng cookie, token hash và hạn dùng.
- **Tại sao edit phải duyệt lại?** Tránh thay nội dung sau phê duyệt để vượt kiểm duyệt.
- **File ở đâu?** Ngoài static, UUID, authorize rồi send_file; DB giữ metadata/SHA256.
- **MySQL khác SQLite test?** Runtime MySQL8 thật, DB test riêng chạy migration; phát hiện khác biệt CHECK exception và khả năng TEXT Unicode.
- **Có gửi email thật chưa?** Console/test capture đã kiểm chứng; SMTP live chưa cấu hình, chưa xác minh.
- **Truy hồi/AI thế nào?** Đã làm: text approved → chunk850/overlap120 → MySQL → BM25 bỏ dấu → top4 → OpenRouter free → kiểm citation/quyền lần nữa. Không embedding/semantic. Demo chỉ trích đoạn, không gọi là LLM; cloud cần consent, có quota/cooldown. Một lượt live đã thành công, không hứa mọi model free luôn hoạt động.
- **Lượt tải có nghĩa gì?** Server phục vụ GET200, không chứng minh client nhận hết; không đếm HEAD/lỗi.
- **Vì sao xuất CSV/PNG bằng server?** Cùng dữ liệu/scope với dashboard, tạo tệp thật để lưu trữ; Matplotlib `Agg` không cần màn hình. CSV có BOM UTF-8 và chặn công thức spreadsheet; PNG không phụ thuộc trình duyệt hay ảnh chụp.

Sinh viên phải đọc toàn hệ thống và tự thực hành các luồng; điền đóng góp thực tế ở TEAM_CONTRIBUTIONS, không lấy nhật ký agent làm thời gian làm việc của sinh viên.
