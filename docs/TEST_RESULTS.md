# Kết quả kiểm chứng thực tế

Đối chiếu cuối ngày **29/11/2026**. Không dùng kết quả SQLite để nhận đã chạy MySQL.

## Đã xác minh

| Lệnh / kiểm tra | Kết quả | Minh chứng |
|---|---|---|
| Cài `requirements.in`, khóa `pip freeze` | Cài thành công 61 package; Python 3.13 Windows | requirements.txt |
| MySQL runtime riêng | **MySQL 8.0.46**, PyMySQL; `127.0.0.1:13307` | evidence/runtime.json |
| `flask --app wsgi db upgrade` | Ba migration chạy trên MySQL thật; 16 bảng (14 core + 2 AI) | migrations/, database/schema.sql |
| `flask --app wsgi db check` | **No new upgrade operations detected** | Schema/model đồng bộ |
| `pytest -q --cov=app` (SQLite) | **204 passed, 0 failed, 0 skipped**; coverage **93,70%** dòng (2023/2159) | evidence/pytest-sqlite.xml; coverage.json |
| `RUN_MYSQL_TESTS=1; pytest -q` | **204 passed, 0 failed, 0 skipped** | evidence/pytest-mysql.xml |
| `scripts/demo_http_client.py` | **26 kiểm tra HTTP thực PASS**, JSON/status/binary download/login CSRF/revoke và TCP MySQL | evidence/http-client.json |
| `tests/test_ai*.py` (`test_ai`, `test_ai_chat`, `test_ai_design`, `test_ai_bonus`) | **100 ca AI pass** (31 + 27 + 3 + 39), provider mock tách live | BM25+MMR, ngữ cảnh nhiều lượt, `/ai/suggest`, lọc tự động SPAM/TOXIC/PII/injection, OpenRouter/Ollama/Gemini, quota, AJAX |
| `tests/test_design.py` + `test_library_design.py` + `test_bonus_ui.py` | **25 ca giao diện/tích hợp pass** (7 + 10 + 8) | navigation, library, comment pre-screening, moderator badge, nút gợi ý AI trên form, multi-provider consent UI |
| `tests/test_reports.py` + `scripts/verify_report_exports.py` | **8 ca pass**; tải thật 4 tệp CSV/PNG, student 12 dòng/admin 16 dòng, PNG 1800×750 | evidence/report-exports.json; report-exports/*.png,csv |
| `tests/test_docker_config.py` | **7 ca cấu hình Docker pass** | `Dockerfile` non-root/healthcheck, `docker-entrypoint.sh` LF, `docker-compose.yml` MySQL/Ollama profile, release secret scan |
| Gọi live 3 nhà cung cấp AI | **HTTP 200 thật** (OpenRouter Free, Google Gemini `gemini-2.5-flash`, Ollama `qwen2.5:1.5b`) | evidence/ai-live.json |
| `scripts/eval_ai_retrieval.py` | **12 câu seed** (BM25 + MMR + ngưỡng cắt 45%), Hit@3 = 1,0; MRR@3 = 1,0; weather ngoài nguồn rỗng | evidence/ai-retrieval-eval.json; không đo LLM |
| Seed-demo hai lần | Không tăng bản ghi/file, không thay mật khẩu | test_cli.py, evidence/package-smoke.json |
| Flask-Mail | capture message text/HTML, reset valid/expired/tamper/single-use đã pass; CLI console có nhãn đúng | test_auth.py; test_cli.py |
| `ruff check app tests scripts config.py wsgi.py` | **All checks passed** | Kiểm tra lint toàn dự án sạch |
| `python -m compileall -q app scripts config.py wsgi.py` | Exit 0 | Không có lỗi cú pháp |
| Chrome E2E desktop/mobile & cô lập tài khoản | **41/41 lượt kiểm tra trang PASS** (0 lỗi console, 0 lỗi HTTP 4xx/5xx, 0 tràn ngang 390px); giữ trang + khôi phục nháp + cô lập dữ liệu giữa `admin_demo` và `student_demo` + AI 2 lượt + retry sai mật khẩu về đúng `/auth/profile` | evidence/browser.json; report/screenshots/*.png |
| Word → DOCX/PDF | **14 trang tổng**, chương 1–5 trang 4–13 = **10 trang**; render 14/14, 6 ảnh thật, Bảng 4.1 gồm 10 dòng | report/validation.json; VALIDATION.md |
| ZIP source sạch + giải nén chạy thử | SHA-256/CRC/scan secret (`OPENROUTER_API_KEY`, `GEMINI_API_KEY`, `.env`/`.local`) PASS; MySQL (`TESTING=False`), seed 2 lần, login/CSRF/dashboard/CSV/PNG/demo AI | evidence/package-smoke.json; dist/RELEASE_VALIDATION.json |

Lượt smoke source sạch sử dụng **venv đã cài và xác minh**, không khẳng định đã tải/cài lại dependency vào một venv thứ hai. Database smoke là `techhub_test` riêng, không dọn dữ liệu `techhub_learning`.

## Lỗi đã phát hiện và khắc phục

1. Terminal Windows cp1252 không in được tiếng Việt: lệnh dùng `-X utf8`, script PowerShell đặt `PYTHONUTF8=1`.
2. MySQL CHECK violation 3819 được PyMySQL ánh xạ OperationalError, không phải IntegrityError như SQLite: assertion kiểm đúng tên constraint và hai lớp driver, không bỏ test.
3. MySQL TEXT giới hạn bytes không đủ body Unicode 30.000 ký tự: migration thứ hai chuyển MEDIUMTEXT; có test emoji/nội dung dài trên cả hai backend.
4. Cảnh báo API cũ: migration dùng `db.engine`; WTForms dùng `SelectChoice`, không truyền choices tuple deprecated.
5. Screenshot CDP ban đầu trả frame trống; không dùng các frame đó. Đã sửa compositor flags và capture có clip, kiểm tra số màu, mở ảnh thật trước nghiệm thu. Ảnh mobile chính xác 390px, không phải ảnh desktop bị cắt.
6. Word ExportAsFixedFormat vào thư mục OneDrive bị treo cả với tài liệu thử đơn giản: đổi sang bản làm việc trong `%LOCALAPPDATA%\Temp\opencode`, cập nhật TOC và `SaveAs2` PDF rồi chép về. Đã xuất thật và kiểm tra font/bố cục.
7. Smoke release ban đầu thấy dữ liệu fixture còn lại trong DB test: chỉ dọn DML bảng thuộc `techhub_test` trước smoke, có guard chặn database khác. Sau sửa PASS; không xóa database runtime.
8. AI: khóa đầu trả 401; khóa thay thế gọi provider thật thành công. Một free model trả lời không đúng citation nên ứng dụng chặn 503, không đổi demo để giả pass; lượt sau có nguồn hợp lệ.
9. BM25 ban đầu nhận false-positive do từ chung “bao/nhiêu” ở câu thời tiết: thêm stopword/ngưỡng overlap và kết hợp **MMR Reranking** (`AI_MMR_LAMBDA=0.7`). Eval sau sửa giữ 12/12 câu đúng; câu ngoài nguồn không có kết quả retrieval.
10. Câu hỏi chung ngoài thư viện được cho phép trả lời kiến thức chung có nhãn **Ngoài học liệu**, không hiện nguồn giả; citation sai số vẫn bị chặn 503.
11. Smoke mới ban đầu giữ CLI `app_context` qua nhiều HTTP request, làm `g.csrf_token` cũ tồn tại sau `session.clear` ở login. Đã tách context của CLI khỏi `test_client`; smoke login→AI POST có CSRF hiện PASS.
12. Bộ quét bí mật trong `scripts/package_release.py` phát hiện chuỗi kiểm thử giả `sk-or-v1-<64hex>` sinh ra trong tên test parametrize của file JUnit XML (`docs/evidence/pytest-mysql.xml`). Đã gán `ids=[...]` tường minh cho `test_screen_text_blocks_violations` trong `tests/test_ai_bonus.py` và xác nhận `local_secret_scan: PASS`.
13. Lỗi HTTP 409 khi kiểm duyệt học liệu đã `approved` (như `/admin/moderation/12`) do dropdown vẫn mặc định chọn `approve`: đã lọc tùy chọn theo trạng thái hiện tại, bổ sung thao tác `restore` (`hidden -> approved`), và xử lý flash thông báo sạch trên route HTML.
14. Lỗi `/favicon.ico` 404 trên console trình duyệt: đã bổ sung `app/static/favicon.svg`, `<link rel="icon">` và route `/favicon.ico` trả 200.
15. Cải tiến trải nghiệm đăng nhập/đăng xuất và bảo mật theo tài khoản: giữ nguyên trang đang xem qua `next` (kể cả khi nhập sai mật khẩu hoặc đăng xuất từ `/auth/profile`), khôi phục bản nháp và hội thoại AI riêng từng tài khoản (`techhub:u-<id>:*` trong `sessionStorage`), không rò rỉ chéo giữa các tài khoản.
16. Cải tiến chất lượng Trợ lý AI: cập nhật mặc định Gemini lên `gemini-2.5-flash` (`gemini-2.0-flash` cũ trả 404), cắt đoạn BM25 điểm thấp dưới 45% điểm cao nhất, tinh chỉnh system prompt trả lời thẳng trọng tâm trước rồi mới trích dẫn `[n]`, loại bỏ markdown thừa và bổ sung ngữ cảnh 4 lượt gần nhất phía client (có lọc prompt injection).

## Chưa xác minh / chưa triển khai

- **SMTP LIVE NOT VERIFIED**: chưa cấu hình tài khoản SMTP thật, không gửi email ra ngoài.
- **Docker daemon build**: đã kiểm thử cấu trúc `Dockerfile`, `scripts/docker-entrypoint.sh`, `docker-compose.yml` bằng 7 ca tự động (`test_docker_config.py`); chưa chạy build ảnh trên Docker Desktop trong môi trường CI này.
- **AI/RAG đã triển khai đầy đủ (BM25+MMR, đa nhà cung cấp OpenRouter/Ollama/Gemini, ngữ cảnh 4 lượt phía trình duyệt, `/ai/suggest`, lọc tự động sơ cấp)**; chưa embeddings/semantic/OCR hoặc lưu lịch sử chat dài hạn trên CSDL.
- **Đã hoàn tất cập nhật giao diện chữ to trình chiếu** (`18px` body, `16px` nav/nút/bảng, sàn metadata `12–13px`, tương phản cao `--ink-3: #435164`, tiêu đề tab `TechHub`), chụp mới toàn bộ 11 ảnh giao diện và xuất lại báo cáo DOCX/PDF chuẩn khung trang bìa Đại học Văn Lang.
- Chưa có benchmark tải lớn, pen-test/fuzzing toàn diện, antivirus/OCR, backup tự động hay triển khai HTTPS Internet.
