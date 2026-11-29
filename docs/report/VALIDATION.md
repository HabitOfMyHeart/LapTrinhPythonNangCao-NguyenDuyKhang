# Kiểm tra báo cáo

**Đã tạo thật**:
- `2374802010212_NguyenDuyKhang_TechHubLearning_BaoCao.docx`
- `2374802010212_NguyenDuyKhang_TechHubLearning_BaoCao.pdf`

## Nguồn và cách tạo

`scripts/build_report.py` cập nhật trực tiếp tệp báo cáo dựng từ mẫu chính thức `Mau_Bao_Cao_DoAn_LapTrinhPythonNangCao.docx` (giữ nguyên khung bìa hoa văn, trang bìa, bảng Rubric, mục lục tự động, header/footer “Biên soạn: Nguyễn Thị Mỹ Linh”, khổ giấy A4 và lề chuẩn), chèn logo chính thức Trường Đại học Văn Lang (`docs/report/vlu-logo.jpg`), điền bảng 2 thành viên nhóm (Nguyễn Duy Khang – `2374802010212`; Nguyễn Hoàng Phúc Nguyên – `2174802010146`, lớp `261_71ITSE31003_01`), căn giữa hoàn chỉnh nội dung và bảng thành viên trong khung hoa văn trang bìa và trình bày nội dung dạng gạch đầu dòng ngắn gọn có nhãn in đậm dễ theo dõi.

`scripts/export_report.ps1` dùng Microsoft Word COM để cập nhật trường Mục lục (TOC), đánh lại số trang, lưu DOCX rồi `SaveAs2` sang PDF thật ngoài thư mục đồng bộ OneDrive (`%LOCALAPPDATA%\Temp\opencode`) rồi sao chép về.

## Kết quả kiểm tra ngày 29/11/2026

- **14 trang tổng**; bìa trang 1 (đã chèn logo Đại học Văn Lang), rubric trang 2, mục lục trang 3; **chương 1–5 từ trang 4 đến trang 13 = 10 trang** (đúng giới hạn 5–10 trang); tài liệu tham khảo và phụ lục gọn trong trang 14.
- **Trình bày đầy đủ 5 tính năng mở rộng & cập nhật số liệu mới nhất** trong các mục 1.2, 1.3, 3.1, 3.7 (CLO3), 3.8, 4.2 (204/204 SQLite & MySQL 8.0.46, coverage 93,70%, Chrome E2E 41/41 lượt kiểm tra, Bảng 4.1 gồm 10 dòng) và Chương 5: (1) MMR Reranking + ngưỡng lọc nhiễu, (2) Trợ lý gợi ý thẻ & tóm tắt `/ai/suggest`, (3) Bộ lọc kiểm duyệt nội dung tự động sơ cấp, (4) Đa nhà cung cấp LLM (OpenRouter Free, Ollama cục bộ offline, Gemini API `gemini-2.5-flash`) kèm ngữ cảnh nhiều lượt cô lập theo tài khoản, và (5) Đóng gói triển khai Docker & Docker Compose.
- **Bố cục chuẩn mực**: sử dụng đoạn `<w:p>` thật có gạch đầu dòng in đậm nhãn, không dùng ngắt dòng mềm trong căn đều, không trang trống/thưa, không tiêu đề lẻ cuối trang, không trùng đoạn hay lỗi thiếu dấu cách.
- A4 **21 × 29,7 cm**; font nội dung **Times New Roman 13**; giãn dòng body **1,5**; Mục lục và số trang khớp tuyệt đối.
- Trang hướng dẫn cuối mẫu đã xóa.
- **6 ảnh thật chụp mới ngày 29/11/2026** theo đúng giao diện chữ to trình chiếu (`1366px`, tiêu đề tab `TechHub`, Trang chủ, Đăng nhập, Thư viện lọc/phân trang, Biểu mẫu chia sẻ kèm nút Gợi ý thẻ & tóm tắt AI, Dashboard thống kê Chart.js + xuất CSV/PNG Matplotlib, và Trợ lý AI đa nhà cung cấp ở chế độ demo có liên kết nguồn trích dẫn xác thực). Minh chứng gọi OpenRouter miễn phí thực (HTTP 200) tách riêng tại `docs/evidence/ai-live.json`.
- `validate_report.py` đọc PDF bằng `pypdf`, **render 14/14 trang bằng PDFium**, kiểm tra trực quan toàn bộ `page-01.png`, `page-10.png`, `page-11.png`, `contact-sheet.png` và `extracted.txt`; trang bìa nằm gọn cân xứng trong khung hoa văn, Bảng 2.1 và Bảng 4.1 (10 dòng) không bị tách cắt qua trang.

## Lưu ý nộp bài

- Nếu cần đổi tên tệp `.docx`, `.pdf` và `.zip` theo quy cách `MãSV_Họ và tên SV_...` của lớp học phần thì đổi trực tiếp trước khi nộp (nếu chỉnh sửa thêm chữ trong Word, nhấn chuột phải Mục lục → *Update Field* rồi *Save As PDF*).
