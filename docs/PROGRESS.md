# Tiến độ và bàn giao

Phiên thực hiện kỹ thuật: **26/10–04/11/2026**. Đây là nhật ký agent, không phải thời gian làm việc hay đóng góp của sinh viên.

## Các mốc đã đạt

- [x] Phase0: Kiểm kê workspace rỗng; đọc mẫu Word/rubric, RAG, slide database/email/network, ví dụ factory/MySQL. Có SOURCE_AUDIT và checklist.
- [x] Phase1: Factory/config/extensions,7 Blueprint,16 bảng (14 core+2 AI),3 migration; MySQL8.0.46 riêng cổng13307, giữ nguyên MySQL80 sẵn có.
- [x] Phase2: Đăng ký/login/logout, hồ sơ/đổi mật khẩu, roles; admin taxonomy/account; posts Markdown/CRUD.
- [x] Phase3: File PDF/DOCX/PPTX thật, validation, upload ngoài static, pending/approve/reject/hide, protected download, edit→pending và audit.
- [x] Phase4: Tìm/lọc/phân trang/sort, bookmark/comment, dashboard query thật, API Bearer/JSON/status/authorization.
- [x] Phase5 core: Flask-Mail console và reset một lần/hết hạn; 26 bước requests HTTP thật, TCP MySQL admin và revoke.
- [x] Phase5B theo yêu cầu bổ sung: chatbot RAG/OpenRouter free-only; index24 đoạn/12 học liệu, BM25/consent/citation/quota/demo tách biệt; live200 model `dots-studio/dots-3-note-preview:free`, nguồn /resources/3; eval12 câu Hit@3/MRR@3=1,0.
- [x] Phase6: Responsive/mobile390px, CSRF/XSS/policy; **146/146 SQLite + 146/146 MySQL**, coverage94,35%;60 ca AI,8 ca CSV/PNG và17 ca giao diện/thư viện trong146;ruff/compileall/dbcheck pass.
- [x] Phase7: README/API/database/architecture/testcases/demo/contributions và AI_RAG/AI_EVAL_RESULTS; ERD/use case cập nhật; DOCX/PDF từ mẫu, thêm nội dung AI và ảnh demo có nhãn. Số trang cuối/ảnh render ở report/VALIDATION.md; ZIP loại/scan OpenRouter key, smoke từ bản giải nén.
- [x] Phase8 (30/10): Kiểm kê toàn bộ 156 tệp ngoài +573 tệp trong ZIP của bộ tài liệu mới, trích 2.098 trang PDF; áp dụng BTTH Chương5 (Matplotlib/Agg, PNG 1800×750), Chương6 (CSV UTF-8, chống công thức), Chương8 (zoneinfo `Asia/Ho_Chi_Minh`, thêm test) và Chương11 (tách service/route). Dashboard có nút tải CSV/PNG theo đúng phạm vi quyền; 8 test mới; báo cáo cập nhật 10 trang chính.
- [x] Phase9 (30/10): Sửa trải nghiệm chatbot: câu hỏi chung không có trong học liệu vẫn được AI thật trả lời, gắn nhãn **Ngoài học liệu** và không hiện nguồn giả; model tự chối được retry một lần; citation sai số vẫn chặn503. Thêm3 ca AI, kiểm chứng live HTTP cho “cơ sở dữ liệu là gì”.
- [x] Phase10 (04/11): Khôi phục tài khoản demo bằng `seed-demo --reset-passwords` (khóa file luôn là username); sửa script chụp ảnh (page target, phát `change`, profile tạm, chống ảnh cũ) và chụp lại11 ảnh thật; thêm26 ca async chat,3 ca AI design,17 ca giao diện/thư viện; dựng lại báo cáo từ mẫu mới và đóng gói lại source.

Mốc bàn giao sau Phase10: **146/146 test mỗi backend**, PDF14 trang tổng,10 trang chương1–5 (4–13), đã render14/14; source ZIP159 tệp, SHA-256/CRC/secret scan trong `dist/RELEASE_VALIDATION.json`, smoke MySQL+CSV/PNG+AI demo PASS. Key không có trong ZIP. File `docs/evidence/ai-live.json` ghi model live thực tế, không phải test mock; câu hỏi chung đã thử live HTTP200 với nhãn Ngoài học liệu.

## Trạng thái phạm vi

| Phần | Trạng thái |
|---|---|
| P0 kỹ thuật | **DONE** trong phạm vi demo local và mail console đã kiểm chứng |
| Báo cáo và source | **DONE bản kỹ thuật**; **PARTIAL bản nộp cá nhân**, cần điền thông tin/xác nhận học vụ |
| P1 | **PARTIAL**: có TCP admin, audit/moderation, ẩn comment, token revoke; chưa có report-violation, đổi email, mail thông báo duyệt |
| SMTP ngoài mạng | **NOT VERIFIED**, không có thông số cấu hình thật |
| P2/AI | **DONE** bản RAG BM25 + OpenRouter free-only + demo; live200 đã xác minh. Chưa embeddings/semantic/OCR/memory; free model có thể lỗi/quota/citation sai |

## Cần sinh viên thực hiện trước khi nộp

- [ ] **CẦN XÁC NHẬN: giảng viên đã duyệt đề tài TechHub Learning hay chưa?**
- [ ] Điền họ tên/MSSV/nhóm<=3, phân công và đóng góp thật, đề tài số, tháng/năm nộp; thêm logo chính thức.
- [ ] Xác nhận lớp/GV được giữ từ mẫu. Không suy diễn ngày nộp ngoài “tuần thứ11”.
- [ ] Đọc toàn source, tự chạy demo và chuẩn bị trả lời vấn đáp; đổi tên file theo quy định MSSV/họ tên.
- [ ] Sau sửa nội dung báo cáo, xuất lại PDF/cập nhật TOC và kiểm tra số trang.

## Lệnh tiếp tục

`powershell -ExecutionPolicy Bypass -File scripts/run.ps1` → http://127.0.0.1:5000. Mật khẩu demo xem `.local/demo_accounts.json` cục bộ, không đóng gói. `scripts/package_release.py --smoke` tái tạo ZIP sau khi thay đổi; thao tác dữ liệu chỉ trong database test có guard.
