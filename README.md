# TechHub Learning

**XÂY DỰNG HỆ THỐNG CHIA SẺ VÀ QUẢN LÝ HỌC LIỆU CÔNG NGHỆ THÔNG TIN BẰNG PYTHON FLASK VÀ MYSQL.**

Website tiếng Việt: đăng ký/đăng nhập, hồ sơ, bài viết Markdown, học liệu PDF/DOCX/PPTX, kiểm duyệt (kèm bộ lọc tự động sơ cấp), tìm kiếm/phân trang, bookmark/bình luận, dashboard Chart.js có xuất CSV/PNG Matplotlib, email khôi phục mật khẩu, REST API `/api/v1`, trợ lý gợi ý thẻ & tóm tắt (`/ai/suggest`), trợ lý AI RAG (BM25 + MMR Reranking, đa nhà cung cấp OpenRouter Free / Ollama cục bộ / Gemini API) và đóng gói triển khai Docker Compose.

**Đề tài tự chọn chờ xác nhận phê duyệt của giảng viên.** Điền thông tin nhóm/MSSV và xác nhận lớp ở `docs/RUBRIC_CHECKLIST.md` trước khi nộp. Chi tiết AI/RAG, gợi ý nội dung và lọc tự động xem `docs/AI_RAG.md`.

## Chạy ngay trên máy hiện tại

Mở PowerShell tại thư mục `DO_AN`:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run.ps1
```

Truy cập **http://127.0.0.1:5000**. Nếu server đã chạy thì dùng URL trực tiếp, không chạy thêm cùng cổng. Đọc mật khẩu demo **trên máy của bạn**:

```powershell
Get-Content .local/demo_accounts.json
```

Các tên tài khoản: `student_demo`, `moderator_demo`, `admin_demo`. Mật khẩu được sinh ngẫu nhiên khi seed; không có mật khẩu chung trong source. Đổi mật khẩu nếu triển khai ngoài máy cá nhân.

## Chạy nhanh bằng Docker & Docker Compose

```powershell
Copy-Item .env.example .env
# Điền SECRET_KEY và mật khẩu MySQL trong .env (không commit .env)
docker compose up --build
# Hoặc chạy kèm Ollama cục bộ offline:
docker compose --profile ai-local up --build
```

Chi tiết cấu hình container, biến môi trường Ollama/Gemini và lệnh nạp model xem mục 11 trong `HUONG_DAN_CHAY.md`.

## Cài từ thư mục sạch trên Windows

Đã kiểm tra Python **3.13**, MySQL **8.0** (phiên bản chi tiết trong `docs/evidence/runtime.json`). Dependencies khóa ở `requirements.txt`; Bootstrap 5.3.3 và Chart.js 4.4.8 kèm license ở `app/static/vendor`, không cần CDN khi demo. Matplotlib dùng backend Agg để xuất PNG trên server; `tzdata` bảo đảm `Asia/Ho_Chi_Minh` hoạt động cả trên Windows.

### Thiết lập tự động với MySQL đã cài

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
powershell -ExecutionPolicy Bypass -File scripts/run.ps1
```

`setup.ps1` tạo `.venv`, cài dependency, tạo MySQL **instance riêng** từ `C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqld.exe`, migration và seed. Nếu MySQL ở chỗ khác, đặt `$env:MYSQL_BIN='đường dẫn\bin'` trước khi chạy.

- Cổng local: **13307**, chỉ bind `127.0.0.1`. Thư mục dữ liệu: `.local/mysql-data`.
- Database: `techhub_learning`; test riêng: `techhub_test`.
- Secret và URL kết nối sinh trong `.env`; mật khẩu quản trị instance riêng trong `.local/mysql.json`.
- Không sửa service MySQL80, không dò mật khẩu, không xóa database sẵn có.

### Cài thủ công / dùng MySQL của bạn

```powershell
$env:PYTHONUTF8='1'
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
# Điền SECRET_KEY vừa sinh, DATABASE_URL, PUBLIC_BASE_URL trong .env.
# Tạo database/account riêng bằng database/create_database.sql sau khi thay placeholder.
.\.venv\Scripts\python.exe -m flask --app wsgi db upgrade
.\.venv\Scripts\python.exe -m flask --app wsgi seed-demo
.\.venv\Scripts\python.exe -m waitress --listen=127.0.0.1:5000 wsgi:app
```

Tạo quản trị viên riêng (CLI hỏi mật khẩu, không qua form public):

```powershell
.\.venv\Scripts\python.exe -X utf8 -m flask --app wsgi create-admin
```

Tắt instance dự án khi không dùng (dừng web server trước bằng Ctrl+C):

```powershell
.\.venv\Scripts\python.exe scripts/local_mysql.py stop
```

## Luồng demo & 5 tính năng mở rộng mới

1. **Chia sẻ học liệu + Gợi ý thẻ & tóm tắt AI (`/ai/suggest`)**: Student mở biểu mẫu chia sẻ học liệu hoặc bài viết → bấm **Gợi ý thẻ & tóm tắt** (chạy 100% offline, bảo vệ CSRF) → đăng học liệu vào trạng thái `pending`.
2. **Kiểm duyệt + Bộ lọc tự động sơ cấp (`app/ai/moderation.py`)**: Bình luận chứa spam, ngôn từ công kích, prompt injection hoặc thông tin cá nhân (SĐT/CCCD/email) bị chặn ngay HTTP 400; kiểm duyệt viên thấy nhãn **Kiểm duyệt tự động** sơ bộ ngay trong bảng duyệt trước khi approve/reject có lý do.
3. **Thư viện, tìm kiếm & phân trang**: Guest tìm/lọc, chuyển trang, tải tệp; User lưu và bình luận. Sửa metadata học liệu approved → tự quay về `pending`.
4. **Dashboard & xuất CSV/PNG Matplotlib**: Thành viên xem phạm vi của mình, moderator/admin xem toàn hệ thống; tải CSV UTF-8 BOM (vô hiệu hóa công thức) và PNG 1800×750 từ cùng nguồn số liệu.
5. **Trợ lý AI RAG nâng cao (MMR Reranking, Đa nhà cung cấp LLM & Ngữ cảnh nhiều lượt)**: Truy hồi BM25 bỏ dấu tiếng Việt (tự động lọc bỏ đoạn điểm thấp dưới 45% top score) kết hợp **MMR Reranking** (`AI_MMR_LAMBDA=0.7`) đa dạng hóa nguồn trích dẫn; hỗ trợ **OpenRouter Free** (`openrouter/free`, cần consent), **Ollama cục bộ offline** (`qwen2.5:1.5b` / `qwen2.5:3b`, chống SSRF, không cần consent đám mây), **Gemini API** (`gemini-2.5-flash`, cần consent) và **chế độ demo offline**; hỗ trợ tối đa 4 lượt ngữ cảnh hội thoại cô lập riêng theo từng tài khoản trong `sessionStorage` cùng giữ nguyên trang/dữ liệu nháp khi đăng xuất–đăng nhập lại.

## Chatbot AI & Cấu hình đa nhà cung cấp

Đăng nhập → **Trợ lý AI** → chọn nhà cung cấp → nhập câu hỏi → đồng ý gửi dữ liệu (chỉ yêu cầu với `openrouter` và `gemini`) → Gửi. Router **`openrouter/free`** tự chọn model free, không chuyển model trả phí. Đã gọi thật HTTP 200 với model `dots-studio/dots-3-note-preview:free`, nguồn `/resources/3` (`docs/evidence/ai-live.json`).

Khóa chỉ đặt trong `.env` (bản ZIP **không có key**): `OPENROUTER_API_KEY`, `GEMINI_API_KEY`, `GEMINI_MODEL=gemini-2.5-flash`, `OLLAMA_BASE_URL=http://127.0.0.1:11434`, `OLLAMA_MODEL=qwen2.5:1.5b`, `AI_MMR_LAMBDA=0.7`, `AI_TIMEOUT_SECONDS=180`.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m flask --app wsgi db upgrade
.\.venv\Scripts\python.exe -X utf8 -m flask --app wsgi ai index-resources
```

Demo chỉ trích đoạn, có nhãn **không dùng LLM**. Câu hỏi chung không có trong học liệu vẫn được AI trả lời kèm nhãn **Ngoài học liệu** và không hiện nguồn giả. [Cấu hình & giới hạn chi tiết](docs/AI_RAG.md).

## Email và API

```powershell
.\.venv\Scripts\python.exe -X utf8 -m flask --app wsgi mail-demo student_demo
.\.venv\Scripts\python.exe -X utf8 scripts/demo_http_client.py
```

`MAIL_BACKEND=console`: Flask-Mail capture/suppress, liên kết reset in terminal, **không gửi email SMTP thật**. Link dùng một lần, hạn 30 phút; đổi mật khẩu thu hồi session/token cũ. **SMTP LIVE NOT VERIFIED**.

API `/api/v1` nhận Bearer random, DB chỉ lưu hash SHA-256, hạn 1 giờ, revoke. Public chỉ liệt kê approved/published. Xem `docs/API.md`, `docs/api_examples.http`.

## Kiểm thử

Kết quả xác minh toàn hệ thống ngày 29/11/2026: **204/204 SQLite**, **204/204 MySQL 8.0.46** (0 lỗi, 0 bỏ qua), coverage **93,70%** (`2023/2159` dòng); gồm **100 ca AI** (MMR, hội thoại nhiều lượt, `/ai/suggest`, lọc tự động, OpenRouter/Ollama/Gemini, quota, AJAX), **25 ca giao diện/tích hợp**, **8 ca CSV/PNG**, **7 ca cấu hình Docker**, **26 kiểm tra HTTP/TCP thực**, **41 lượt kiểm tra Chrome E2E desktop/di động 390px** (0 lỗi console/HTTP/tràn ngang, kiểm chứng giữ trang & cô lập tài khoản) và gọi thực cả 3 nhà cung cấp AI (OpenRouter/Gemini/Ollama) HTTP 200. Retrieval eval 12 câu seed (BM25 + MMR): `Hit@3 = 1,0` và `MRR@3 = 1,0`. Source giải nén smoke PASS trên MySQL + demo AI. Độ dài báo cáo cuối (14 trang, chương 1–5 = 10 trang) xem `docs/report/VALIDATION.md`. Chi tiết ở `docs/TEST_RESULTS.md`.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest -q
$env:RUN_MYSQL_TESTS='1'
.\.venv\Scripts\python.exe -X utf8 -m pytest -q
Remove-Item Env:RUN_MYSQL_TESTS
.\.venv\Scripts\ruff.exe check app tests scripts config.py wsgi.py
.\.venv\Scripts\python.exe -m compileall -q app scripts config.py wsgi.py
.\.venv\Scripts\python.exe -X utf8 -m flask --app wsgi db check
```

Test mặc định dùng SQLite in-memory **chỉ cho test**; runtime từ chối SQLite. Test MySQL chỉ cho phép database tên `techhub_test`.

## Bộ bàn giao

- `app/`, `config.py`, `wsgi.py`, `migrations/`, `tests/`, `Dockerfile`, `docker-compose.yml`, `.dockerignore`: mã nguồn & cấu hình triển khai.
- `database/schema.sql`: DDL xuất từ migration; `erd.mmd`, `erd.drawio`, `erd.png`; seed CLI tạo tệp mẫu **thật**, tự biên soạn.
- `docs/usecase.drawio`, `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, `docs/SOURCE_AUDIT.md`, `docs/AI_RAG.md`.
- `docs/report/2374802010212_NguyenDuyKhang_TechHubLearning_BaoCao.docx` và `.pdf` (14 trang tổng, chương 1–5 = 10 trang); trạng thái định dạng ở `docs/report/VALIDATION.md`.
- `docs/DEMO_SCRIPT.md`, `docs/TEST_CASES.md`, `docs/RUBRIC_CHECKLIST.md`, `docs/TEAM_CONTRIBUTIONS.md`.
- GitHub chính thức: `https://github.com/HabitOfMyHeart/LapTrinhPythonNangCao-NguyenDuyKhang`
- `dist/2374802010212_NguyenDuyKhang_TechHubLearning_MaNguon.zip`: source sạch khi chạy `scripts/package_release.py --smoke`, loại toàn bộ `.env`, `.venv`, `.local`, storage, cache và reference gốc. Bản hiện tại có **180 tệp**, SHA-256/CRC/secret scan trong `dist/RELEASE_VALIDATION.json`.

Không đưa `.local` lên GitHub: chứa MySQL data và mật khẩu demo. Không gửi tài liệu môn học gốc trong ZIP sản phẩm.
