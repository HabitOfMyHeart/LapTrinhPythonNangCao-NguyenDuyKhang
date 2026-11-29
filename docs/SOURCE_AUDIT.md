# Đối chiếu nguồn

Kiểm kê trực tiếp ngày 26/10/2026, bổ sung bộ tài liệu mới ngày 30/10/2026. Workspace `DO_AN` ban đầu rỗng. Tệp tham khảo ở thư mục cha; không đưa mã mẫu vào sản phẩm. Text trích xuất phục vụ kiểm tra trong `docs/reference/` (không đóng gói). Script tái tạo: `scripts/audit_sources.py` và `scripts/audit_course_materials.py`.

## Bộ tài liệu cập nhật 30/10/2026

Thư mục `SlideBaiGiang_BaiTapThucHanh_LapTrinhPythonNangCao` được kiểm kê đệ quy, gồm cả thành viên ZIP. Kết quả: **156 tệp ngoài + 573 tệp trong 2 ZIP = 729 bản ghi**, **2.098 trang PDF** đã trích toàn văn, **705 tệp văn bản** trích xuất, **22 ảnh** kiểm metadata/kích thước, **0 lỗi đọc**. Có **467 nội dung byte-duy nhất**; bản trùng được đánh dấu bằng SHA-256 thay vì đọc lặp. Danh mục đầy đủ: `docs/evidence/course-materials-inventory.json`; chỉ mục: `docs/reference/course-2026-10-30/index.txt`; điều hướng trang/khai báo hàm: `navigation.txt`.

Đã đối chiếu:

| Nhóm | Số lượng / nội dung | Cách xử lý |
|---|---|---|
| PDF BTTH Chương1–11 | 11 tệp, 95 trang | Đọc mục tiêu, 5 bài tập, phần PharmaApp và tổng kết từng chương |
| PDF slide Chương1–11 | 11 tệp | Đọc mục tiêu/tổng kết, đối chiếu kỹ thuật với BTTH |
| Sách tham khảo | Meier 2019; Grinberg 2018; Sarker 2017 | Trích toàn văn 2.098 trang PDF của cả bộ; đọc TOC và chương liên quan của 3 sách, không khẳng định thuộc từng câu |
| HTML Flask | Chương1–7, Microblog, RAG, hướng dẫn | Đọc cấu trúc/mục tiêu; so sánh với bản cũ |
| ZIP mã nguồn | `MaNguon_GUI`, `MaNguon_Slide_Flask`, `MaNguon_Microblog_LLM_RAG` | Kiểm kê thành viên; đọc docstring/import/định nghĩa của 105 tệp `.py` ngoài và các tệp trong ZIP, SQL, UI, TOML; không chạy toàn bộ ví dụ GUI |
| Mẫu báo cáo | `Mau_Bao_Cao_DoAn_LapTrinhPythonNangCao.docx` | So sánh văn bản với bản cũ: **không khác nội dung**; chỉ dòng “Biên soạn” trong các HTML thay đổi |
| Ảnh | 22 ảnh | Kiểm định dạng/kích thước; xem contact sheet; trang PDF trắng được render lại để xác nhận trắng thật |

**Áp dụng có chọn lọc, không sao chép mã:**

- **Chương5 – Matplotlib:** `app/services/reports.py` dùng `Figure`/`Axes`, backend `Agg`, hai biểu đồ con, nhãn tiếng Việt, `MaxNLocator(integer=True)`, trường hợp không có dữ liệu; xuất PNG 1800×750. Trang dashboard và route tải file dùng cùng số liệu phân quyền.
- **Chương6 – luồng/mạng/CSV:** xuất CSV bằng `csv` + UTF-8 BOM, tên tệp attachment, `Cache-Control: no-store`; nhãn bắt đầu bằng `= + - @` được thêm `'` để chống công thức độc hại. Không đưa Tkinter/threading GUI vào web vì không phù hợp đề tài Flask.
- **Chương7 – MySQL:** giữ PyMySQL + SQLAlchemy thay vì `mysql-connector-python` của bài GUI; đã có transaction, FK, CHECK, migration và test MySQL thật.
- **Chương8 – đa ngôn ngữ/kiểm thử:** `zoneinfo` + `tzdata` hiển thị `Asia/Ho_Chi_Minh`; thêm 8 ca pytest cho CSV/PNG/múi giờ/quyền.
- **Chương11 – thực hành tốt:** tách `services/reports.py`, `services/formatting.py`; hàm render thuần, không truy cập request/DB; route mỏng, có khóa thread cho cache Matplotlib.
- Các bài Tkinter/wxPython/PyQt5, dashboard GUI, đóng gói `.exe` không áp dụng cho đồ án web; chỉ dùng để đối chiếu tư duy module/thread/testing, không ép vào sản phẩm.

### Đối chiếu từng chương BTTH

| Chương | Nội dung đã đọc | Áp dụng vào TechHub |
|---|---|---|
| 1 | Form, widget, biến, sự kiện | Form HTML/Flask-WTF, validate server, flash |
| 2 | pack/grid/frame, notebook | CSS grid/flex, layout responsive, navbar/menu mobile |
| 3 | messagebox, tooltip, progress, canvas | Flash/alert, trạng thái tải, empty state; không dùng Tk canvas |
| 4 | Dữ liệu, lớp, kế thừa | Model ORM, service, quan hệ; không chép lớp GUI |
| 5 | Matplotlib Figure/Axes, lưu ảnh | `report_png`, backend Agg, 2 subplot, nhãn Việt |
| 6 | Thread, queue, socket, HTTP | Waitress/requests/TCP check; CSV stream; không thêm GUI thread |
| 7 | MySQL CRUD, transaction, SQLite fallback | MySQL8 + PyMySQL/SQLAlchemy, migration, rollback, test MySQL |
| 8 | I18N, zoneinfo, logging, unittest | `zoneinfo` giờ Việt, pytest, log lỗi không lộ secret |
| 9 | wxPython | Không áp dụng; chỉ đối chiếu sự kiện/layout |
| 10 | PyQt5, model/view | Không áp dụng; giữ Jinja/HTML |
| 11 | PEP8, package, factory, test | Factory/Blueprint/service, ruff, cấu trúc package |

Không chuyển bài tập GUI sang web chỉ để “đủ bài”: mục tiêu đồ án là Flask/MySQL theo mẫu báo cáo. Phần GUI được ghi nhận là nguồn tham khảo, không phải chức năng nộp.

## Nguồn thực tế đã đọc

| Nguồn | Kích thước | Đối chiếu |
|---|---:|---|
| `Mau_DO_AN/Mau_Bao_Cao_DoAn_LapTrinhPythonNangCao.docx` | 27.538 byte | Đọc XML toàn văn, bảng rubric và quy định |
| `Mau_DO_AN/flask_micro_project_advanced_LLM_RAG.html` | 283.245 byte | Truy hồi, chunk, embedding, demo không phải LLM; WordLlama thiên về tiếng Anh |
| `Mau_DO_AN/MaNguon_Microblog_LLM_RAG.zip` | 163.693 byte; 148 mục | Kiểm kê; đọc `app/ai/rag.py`: index, retrieval, citation, guard; không sao chép source |
| `Mau_DO_AN/MaNguon_Slide_Flask.zip` | 299.324 byte | Kiểm kê danh mục, không khẳng định chạy các ví dụ |
| `Mau_DO_AN/flask_chapter7_Large Application Structure.html` | 53.611 byte | App Factory, Blueprint, config, tests |
| `SlideBaiGiang_Python_NangCao.zip` | 5.468.587 byte; 1.025 mục | Trích text slide; đọc chương 7 database/email và chương 9 HTTP/urllib/REST/JSON |
| `BaiTapThucHanh.zip` | 2.831.223 byte; 15 mục | Kiểm kê Lab1–5, NET đọc thêm, HTML chương Flask 1–7 và Microblog |
| `microblog-main.zip` | 49.706 byte; 92 mục | Kiểm kê; chưa chạy mã gốc |
| `CodeDemo/ketnoiweb_mysql.py` | Đọc trực tiếp 107 dòng | Kết nối MySQL, model Role/User, form, mail; không dùng mật khẩu/secret cố định trong ví dụ |
| `CodeDemo/flasky-16a/flasky-16a/app/__init__.py` | Đọc trực tiếp 41 dòng | Extension init_app, factory, main/auth/api Blueprint |

`Mau_DO_AN.rar` tồn tại (665.414 byte); ưu tiên đọc thư mục `Mau_DO_AN` đã giải nén do người dùng đính kèm. Không cần giải nén RAR lại. Bộ PDF bài thực hành cũ trùng nội dung với bộ mới (đã đối chiếu hash/text) nên không đọc lặp; source Flasky/Microblog chỉ đọc phần liên quan, không chạy toàn bộ ví dụ. Mọi tệp trong bộ mới đều có bản ghi kiểm kê, kể cả tệp nhị phân/ảnh.

## Yêu cầu xác nhận từ mẫu Word

- Bìa: Trường Đại học Văn Lang, Khoa Công nghệ thông tin; học phần 71ITSE31003; nhóm lớp mẫu 253_71ITSE31003_01; GV Ths Nguyễn Thị Mỹ Linh. Giữ nguyên từ mẫu, cần sinh viên xác nhận lớp áp dụng.
- Đề tài tự chọn phải được giảng viên duyệt. **CẦN XÁC NHẬN: giảng viên đã duyệt đề tài TechHub Learning hay chưa?**
- Rubric **của đồ án**: CLO2 50%; CLO3 10%; CLO4 20%; CLO5 10%; CLO6 10%.
- Nhóm tối đa 3; báo cáo tuần 11, không có ngày cụ thể; nội dung chương 1–5 dài 5–10 trang, A4, Times New Roman 13, giãn dòng 1,5. Nộp DOCX + PDF + mã nguồn không venv + dữ liệu mẫu; tên tệp theo MSSV/họ tên.
- Chức năng bắt buộc: Flask, đăng ký/đăng nhập, CRUD, tìm kiếm/phân trang, Jinja2, Flask-WTF, SQLAlchemy, Flask-Mail, lập trình mạng/API/JSON.
- Bố cục: chương 1 giới thiệu; chương 2 phân tích/thiết kế; chương 3 xây dựng Flask (3.1–3.8); chương 4 kết quả/kiểm thử; chương 5 kết luận; tham khảo IEEE và phụ lục A/B. Xóa trang chỉ dẫn cuối.

## Ảnh người dùng cung cấp

- Bảng đánh giá toàn học phần: đồ án 50% **điểm học phần**, khác rubric nội bộ đồ án ở trên.
- CLO2 web, CLO3 network, CLO4 thư viện, CLO5 báo cáo/module, CLO6 trách nhiệm. Không ép thêm Tkinter vào đề tài web.
- Giáo trình: B. A. Meier, *Python GUI Programming Cookbook*, Packt, 2019; M. Grinberg, *Flask Web Development*, O'Reilly, 2018; M. O. Faruque Sarker, *Python Network Programming Cookbook*, Packt, 2017. Chỉ xác nhận thông tin từ ảnh, không khẳng định đã đọc nguyên sách.

## Quyết định riêng của dự án

MySQL8 bắt buộc cho runtime, 14 bảng nghiệp vụ, API Bearer, quy trình kiểm duyệt, mục tiêu ít nhất 25 test, tệp PDF/DOCX/PPTX và AI tùy chọn là phạm vi từ yêu cầu TechHub, không gán thành chỉ tiêu chấm điểm của GV. AI chưa có rubric riêng.

Bổ sung27/10/2026 theo yêu cầu người dùng: đã triển khai AI OpenRouter free router, thêm2 bảng (16 tổng). Đã đọc tài liệu chính thức `https://openrouter.ai/docs/guides/routing/routers/free-router`, `https://openrouter.ai/openrouter/free` và hướng dẫn biến thểfree. Router `openrouter/free` khác `openrouter/auto`; không có fallback paid. Việc tích hợp và eval là thiết kế riêng, không phải yêu cầu chấm điểm mới của giảng viên.
