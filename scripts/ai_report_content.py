"""Structured, concise academic content for the TechHub Learning Word/PDF report."""


def content():
    return {
        32: (
            "• Chức năng cốt lõi [1]: đăng ký/đăng nhập, phân quyền, CRUD bài viết/học liệu, tìm kiếm, "
            "lọc, phân trang, biểu mẫu Flask-WTF (CSRF), khôi phục mật khẩu Flask-Mail và REST API.\n"
            "• Chức năng mở rộng: kiểm duyệt tệp PDF/DOCX/PPTX kèm lọc tự động sơ cấp, Dashboard "
            "Chart.js/CSV/PNG Matplotlib, trợ lý AI RAG (MMR, OpenRouter/Ollama/Gemini), gợi ý thẻ/tóm tắt "
            "và đóng gói Docker Compose. Phạm vi: demo Windows/Docker cục bộ; chưa hỗ trợ thanh toán/OCR."
        ),
        41: (
            "CSDL gồm 16 bảng nghiệp vụ (14 bảng lõi, ai_chunks và ai_quotas) cùng alembic_version "
            "với đầy đủ ràng buộc PK/FK, UNIQUE và CHECK chạy trực tiếp trên MySQL 8:\n"
            "• Quan hệ chính: Role–User (1–n), User–Resource (1–n), Resource–ResourceFile (1–1) và "
            "Resource–Tag (n–n qua bảng trung gian resource_tags có khóa chính ghép).\n"
            "• Dữ liệu AI: bảng ai_chunks lưu đoạn văn bản đã duyệt gắn khóa ngoại resource; bảng "
            "ai_quotas chỉ lưu bộ đếm hạn mức theo người dùng/ngày, không lưu lịch sử hội thoại.\n"
            "• Sơ đồ ERD: Hình 2.2 minh họa tổng quan 16 bảng; chi tiết lưu tại database/erd.drawio và erd.mmd."
        ),
        48: (
            "Khởi tạo môi trường chuẩn hóa cho cả máy Windows cục bộ và container Docker:\n"
            "• Chạy cục bộ: tạo venv, cài requirements.txt, cấu hình .env, chạy flask --app wsgi db upgrade "
            "và seed-demo; MySQL chạy instance riêng tại 127.0.0.1:13307 (.local/mysql-data).\n"
            "• Chạy Docker: Dockerfile (python:3.13-slim, user non-root, healthcheck) và docker-compose.yml "
            "dựng đồng bộ MySQL 8.0, Waitress và tùy chọn Ollama (--profile ai-local).\n"
            "• Kiến trúc thư mục: mô hình Large Application Structure gồm app/ (create_app, models, forms, "
            "7 Blueprint auth/main/resources/posts/admin/api/ai, services/, templates/static), tách riêng "
            "migrations/, tests/, scripts/, database/ và docs/. Runtime dùng MySQL; SQLite chỉ cho test."
        ),
        56: (
            "Tầng dữ liệu sử dụng SQLAlchemy 2.x với truy vấn select bind parameter chống SQL injection "
            "và 3 migration Alembic (14 bảng lõi, MEDIUMTEXT cho bài viết Unicode dài, ai_chunks/ai_quotas):\n"
            "• Toàn vẹn nghiệp vụ: xóa học liệu là xóa mềm kèm unlink tệp vật lý; xóa bài viết tự dọn "
            "bình luận; xóa danh mục đang dùng bị FK chặn; seed-demo idempotent tạo 12 học liệu và 4 bài viết.\n"
            "• Đồng bộ chỉ mục AI: duyệt (approve) tự động trích xuất và lập chỉ mục đoạn văn bản; sửa, "
            "ẩn hoặc xóa học liệu sẽ gỡ ngay chỉ mục AI trong cùng transaction."
        ),
        62: (
            "Nhóm phát triển các chức năng mở rộng bám sát nghiệp vụ học liệu và thực tiễn triển khai:\n"
            "• Kiểm duyệt tệp và lọc nội dung tự động sơ cấp: lưu tệp UUID ngoài static/, kiểm tra magic "
            "bytes PDF và cấu trúc ZIP/XML OOXML (giới hạn 10 MB, chặn path traversal/zip-bomb/macro). "
            "Module app/ai/moderation.py tự động sàng lọc bình luận (chặn SPAM, TOXIC, PROMPT_INJECTION, "
            "PRIVATE_INFO như SĐT/CCCD/email) và hiển thị nhãn cảnh báo sơ bộ cho kiểm duyệt viên.\n"
            "• Dashboard phân quyền và xuất báo cáo: tổng hợp số liệu theo vai trò bằng Chart.js 4.4.8, "
            "xuất CSV UTF-8 BOM (vô hiệu hóa công thức bảng tính) và ảnh PNG 1800×750 từ Matplotlib Agg.\n"
            "• Trợ lý AI RAG nâng cao với MMR Reranking: trích xuất học liệu approved thành đoạn 850 ký tự "
            "(overlap 120) [4], truy hồi BM25 bỏ dấu tiếng Việt kết hợp xếp hạng lại đa dạng MMR "
            "(AI_MMR_LAMBDA=0,7, cosine tần suất từ thuần Python) giúp tránh trùng nguồn mà vẫn đạt "
            "Hit@3 = 1,0 và MRR@3 = 1,0 trên 12 câu kiểm định. Kiểm tra trích dẫn [1]..[n], xác minh lại "
            "quyền công khai sau khi gọi LLM và gắn nhãn Ngoài học liệu cho câu hỏi kiến thức chung.\n"
            "• Đa nhà cung cấp LLM & ngữ cảnh nhiều lượt: hỗ trợ OpenRouter Free (openrouter/free), "
            "Ollama cục bộ offline (qwen2.5:1.5b/3b, không cần consent đám mây, chống SSRF), Gemini API "
            "(gemini-2.5-flash) và demo offline; truyền tối đa 4 lượt ngữ cảnh phía trình duyệt cô lập "
            "theo từng tài khoản (sessionStorage), không lưu lịch sử vào CSDL. Đã gọi thực cả 3 nhà cung cấp HTTP 200.\n"
            "• Trợ lý gợi ý thẻ và tóm tắt nội dung (/ai/suggest): trích xuất từ khóa và tóm tắt tự động "
            "100% offline ngay trên biểu mẫu chia sẻ học liệu và bài viết, có bảo vệ CSRF.\n"
            "• Đóng gói triển khai Docker: Dockerfile tối giản kèm healthcheck /api/v1/health, entrypoint "
            "chờ MySQL/chạy migration và docker-compose.yml hỗ trợ triển khai một lệnh kèm profile Ollama."
        ),
        70: (
            "Đồ án đã hoàn thành đầy đủ yêu cầu cốt lõi của học phần với Python Flask và MySQL: quản lý "
            "tài khoản/phân quyền, CRUD bài viết và học liệu, tìm kiếm/lọc/phân trang, Flask-WTF bảo vệ "
            "CSRF, Alembic migration, Flask-Mail khôi phục mật khẩu (console cục bộ) và REST API JSON.\n"
            "• Giá trị mở rộng đạt được: hoàn thiện đồng bộ kiểm duyệt tệp nhị phân, lọc nội dung tự động "
            "sơ cấp, Dashboard xuất CSV/PNG Matplotlib, trợ lý AI RAG tích hợp MMR Reranking, đa nhà cung "
            "cấp LLM (OpenRouter Free, Ollama cục bộ, Gemini API), gợi ý thẻ/tóm tắt (/ai/suggest) và đóng "
            "gói Docker Compose. Hệ thống đạt {tests}/{tests} ca kiểm thử trên cả SQLite và MySQL 8.0.46 "
            "với độ phủ mã nguồn {cov_vn}%.\n"
            "• Bài học kinh nghiệm: nhóm làm chủ kiến trúc Application Factory/Blueprint, tách tầng dịch vụ, "
            "bảo mật web (CSRF, XSS, kiểm tra tệp nhị phân, chống SSRF, băm mật khẩu/token), thiết kế "
            "pipeline RAG an toàn và kiểm thử tự động song song hai hệ quản trị CSDL.\n"
            "• Hạn chế còn tồn tại: gửi email mới xác minh ở chế độ console cục bộ (chưa kiểm chứng SMTP "
            "thực ra Internet); chưa hỗ trợ OCR cho PDF dạng ảnh scan; truy hồi BM25+MMR chưa có embedding "
            "ngữ nghĩa và chưa lưu hội thoại AI dài hạn trên CSDL; chưa triển khai HTTPS thực tế hoặc quét virus tệp.\n"
            "• Hướng phát triển: (1) cấu hình HTTPS reverse proxy, SMTP sản xuất và sao lưu CSDL định kỳ; "
            "(2) kết hợp truy hồi ngữ nghĩa đa ngôn ngữ (vector embedding) và quản lý phiên hội thoại; "
            "(3) mở rộng quy trình báo cáo vi phạm và khảo sát trải nghiệm thực tế từ sinh viên."
        ),
        76: (
            "[4] N. T. M. Linh, “Microblog nâng cao – Tích hợp LLM và RAG,” tài liệu HTML và mã nguồn "
            "học phần 71ITSE31003, đối chiếu ngày 26/10/2026. Tham khảo nguyên lý phân đoạn, truy hồi và "
            "trích dẫn; TechHub tự triển khai BM25+MMR và đa nhà cung cấp LLM theo nghiệp vụ học liệu."
        ),
    }
