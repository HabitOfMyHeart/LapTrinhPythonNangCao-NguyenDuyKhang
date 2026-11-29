# Hướng dẫn chạy TechHub Learning trên máy khác

Bản clone này là mã nguồn sạch: không kèm `.venv`, không kèm database, không kèm
mật khẩu. Máy mới chỉ cần cài công cụ nền, sau đó chạy hai lệnh.

## 1. Yêu cầu trên máy mới

| Thành phần | Ghi chú |
|---|---|
| Windows 10/11 64-bit | Đã kiểm tra trên Windows |
| Python 3.13.x 64-bit | Khi cài nhớ tick **Add python.exe to PATH** |
| MySQL Server 8.0 | Chỉ cần bộ binary; **không** cần bật service MySQL80 |
| Internet | Chỉ lần đầu, để `pip` tải thư viện (hoặc dùng `vendor\wheels`, xem mục 6) |

Mặc định script tự tìm `mysqld.exe` theo thứ tự: biến môi trường `MYSQL_BIN`, `C:\Program Files\MySQL\MySQL Server 8.0\bin` (và `8.*` / `9.*`), XAMPP (`C:\xampp\mysql\bin`), Laragon (`C:\laragon\bin\mysql\mysql-*\bin`), WAMP (`C:\wamp64\bin\mysql\mysql*\bin`) và `PATH`.

Nếu cài ở ổ khác ngoài các đường dẫn trên, đặt biến môi trường `MYSQL_BIN` trỏ tới thư mục `bin` (mục 3).

## 2. Chạy lần đầu

Giải nén ZIP, mở thư mục `TECHHUB_LEARNING`, rồi tại PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
powershell -ExecutionPolicy Bypass -File scripts\run.ps1
```

Hoặc nhấp đúp lần lượt `setup.bat` rồi `run.bat`.

Mở trình duyệt: **http://127.0.0.1:5000**

`setup.ps1` sẽ:

1. Tạo `.venv` (tự dùng `python` hoặc fallback `py -3`) và cài đúng phiên bản trong `requirements.txt`.
2. Tạo một instance MySQL **riêng** ở cổng **13307**, dữ liệu trong `.local\mysql-data`.
   Không sửa service MySQL80, không đụng database có sẵn.
3. Chạy migration, seed 12 học liệu + 4 bài viết + 3 tài khoản demo và lập chỉ mục tìm kiếm AI (`ai index-resources`).
4. Sinh `.env`, `.local\mysql.json` và `.local\demo_accounts.json`.

## 3. MySQL cài ở đường dẫn khác

Đặt biến cho phiên PowerShell hiện tại:

```powershell
$env:MYSQL_BIN='D:\MySQL\MySQL Server 8.0\bin'
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

Để dùng lâu dài cho các cửa sổ mới:

```powershell
setx MYSQL_BIN "D:\MySQL\MySQL Server 8.0\bin"
```

Sau đó mở PowerShell mới rồi chạy `run.ps1`. Nếu thiếu MySQL, script báo rõ đường
dẫn đang tìm thay vì lỗi khó hiểu.

## 4. Tài khoản demo

Mật khẩu được sinh ngẫu nhiên khi seed, không nằm trong mã nguồn:

```powershell
Get-Content .local\demo_accounts.json
```

Ba tài khoản: `admin_demo`, `moderator_demo`, `student_demo`. Đăng nhập tại
`/auth/login`. Không chia sẻ file này khi nộp bài.

## 5. Dừng và chạy lại

- Dừng web: `Ctrl+C` tại cửa sổ đang chạy, hoặc đóng cửa sổ đó.
- Dừng MySQL của dự án:

```powershell
.\.venv\Scripts\python.exe scripts\local_mysql.py stop
```

- Chạy lại web (MySQL tự bật theo): `scripts\run.ps1` hoặc `run.bat`.

## 6. Cài offline (không cần Internet trên máy đích)

Trên máy đang có Internet và đúng Python 3.13 / Windows 64-bit:

```powershell
.\.venv\Scripts\python.exe -m pip download -r requirements.txt -d vendor\wheels --only-binary=:all:
```

Đóng gói lại thư mục (kèm `vendor\wheels`). Trên máy đích, `setup.ps1` tự phát hiện
`vendor\wheels` và cài bằng `--no-index`, không gọi mạng.

## 7. Bật AI thật (tuỳ chọn)

Mặc định `.env` để chế độ demo offline (`LLM_PROVIDER=demo`), không cần API key. Muốn bật AI thật, cấu hình 1 trong 3 nhà cung cấp trong `.env` (chỉ đặt cục bộ, không đưa key vào ZIP):

```text
# Chọn 1 trong 3 nhà cung cấp mặc định: openrouter | gemini | ollama | demo
LLM_PROVIDER=gemini
GEMINI_API_KEY=<key Google AI Studio của bạn>
GEMINI_MODEL=gemini-2.5-flash

# Hoặc OpenRouter miễn phí:
OPENROUTER_API_KEY=<key OpenRouter của bạn>
OPENROUTER_MODEL=openrouter/free

# Hoặc Ollama chạy 100% cục bộ (cài Ollama rồi chạy: ollama pull qwen2.5:1.5b):
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:1.5b
AI_TIMEOUT_SECONDS=180
```

Sửa `.env` xong phải tắt và chạy lại server. Không đưa key vào ZIP khi nộp bài.

## 8. Lỗi thường gặp

| Lỗi | Cách xử lý |
|---|---|
| `running scripts is disabled` | Dùng đúng lệnh có `-ExecutionPolicy Bypass`, hoặc `Set-ExecutionPolicy -Scope Process Bypass` |
| `python` không nhận | Cài lại Python 3.13 và tick **Add to PATH**, mở PowerShell mới |
| Không tìm thấy `mysqld.exe` | Cài MySQL 8.0 hoặc đặt `MYSQL_BIN` (mục 3) |
| `Port 5000 ... in use` | Web đang chạy rồi — mở thẳng URL; hoặc tắt tiến trình đang giữ cổng |
| `Port 13307 ... in use` | Có instance MySQL khác đang dùng cổng; tắt nó hoặc đổi `PORT` trong `scripts/local_mysql.py` |
| Đổi template mà giao diện không đổi | Jinja cache: `Ctrl+C` rồi chạy lại server |
| Đổi `.env` không có tác dụng | Phải khởi động lại server |
| `pip` lỗi mạng | Dùng `vendor\wheels` (mục 6) hoặc kiểm tra proxy |

## 9. Xoá và tạo lại dữ liệu

```powershell
.\.venv\Scripts\python.exe scripts\local_mysql.py stop
Remove-Item .local\mysql-data -Recurse -Force
Remove-Item .local\mysql.json, .env -Force
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

Lưu ý: `.env` chứa `SECRET_KEY` và có thể chứa API key; sao lưu trước khi xoá nếu
cần giữ cấu hình.

## 10. Kiểm thử sau khi chuyển máy

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest -q
```

Bộ test mặc định dùng SQLite in-memory, không cần MySQL. Muốn chạy thêm nhánh
MySQL (dùng database `techhub_test` riêng):

```powershell
$env:RUN_MYSQL_TESTS='1'
.\.venv\Scripts\python.exe -X utf8 -m pytest -q
Remove-Item Env:RUN_MYSQL_TESTS
```

## 11. Chạy bằng Docker & Docker Compose (tuỳ chọn)

Nếu máy đã cài **Docker Desktop** (hoặc Docker Engine + Compose v2), bạn có thể chạy trọn bộ MySQL 8.0 và web Flask mà không cần cài Python/MySQL cục bộ.

### Bước 1: Tạo file `.env` ở thư mục gốc

Tạo `.env` từ `.env.example` và điền mật khẩu/khóa bí mật riêng (không commit hoặc nén `.env` vào ZIP):

```text
SECRET_KEY=<chuỗi hex 64 ký tự từ secrets.token_hex(32)>
MYSQL_DATABASE=techhub_learning
MYSQL_USER=techhub_user
MYSQL_PASSWORD=<mật khẩu mạnh do bạn đặt>
MYSQL_ROOT_PASSWORD=<mật khẩu root mạnh do bạn đặt>
SEED_DEMO=1
```

### Bước 2: Khởi chạy hệ thống

```powershell
docker compose up -d --build
```

Ứng dụng lắng nghe tại **http://127.0.0.1:5000** (kiểm tra trạng thái tại `/api/v1/health`). Container tự chờ MySQL sẵn sàng, chạy `flask db upgrade`, seed dữ liệu mẫu (khi `SEED_DEMO=1`) và lưu dữ liệu bền vững trong các volume `mysql_data`, `uploads_data`.

### Bước 3: Bật AI với Ollama cục bộ hoặc Gemini API

- **Ollama chạy 100% cục bộ (offline, không gửi dữ liệu ra ngoài):**

```powershell
docker compose --profile ai-local up -d --build
docker compose exec ollama ollama pull qwen2.5:3b
```

Sau đó đặt trong `.env` (rồi chạy lại `docker compose --profile ai-local up -d`):

```text
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=qwen2.5:3b
```

- **Gemini API:** đặt trong `.env` và khởi động lại `docker compose up -d`:

```text
LLM_PROVIDER=gemini
GEMINI_API_KEY=<key Gemini của bạn>
GEMINI_MODEL=gemini-2.0-flash
```

### Dừng hệ thống

```powershell
docker compose down
```

Thêm `-v` (`docker compose down -v`) nếu muốn xoá toàn bộ dữ liệu trong volume để dựng lại từ đầu.
