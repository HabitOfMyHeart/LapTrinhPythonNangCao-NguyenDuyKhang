# Trợ lý AI RAG, Gợi ý Nội dung & Kiểm duyệt Tự động

**ĐÃ TRIỂN KHAI** tại `/ai/assistant` (đăng nhập), `POST /ai/suggest` (đăng nhập, CSRF) và `POST /api/v1/ai/ask` (Bearer). Hệ thống hỗ trợ **đa nhà cung cấp LLM**: **OpenRouter Free** (`openrouter/free` — không fallback trả phí), **Ollama cục bộ offline** (`qwen2.5:1.5b` / `qwen2.5:3b` qua HTTP localhost/Docker, không gửi dữ liệu ra ngoài), **Gemini API** (`gemini-2.5-flash`, chuẩn OpenAI-compatible) và **chế độ demo offline**.

**ĐÃ GỌI THẬT THÀNH CÔNG CẢ 3 NHÀ CUNG CẤP**: OpenRouter Free HTTP 200 (nguồn `/resources/3`, `docs/evidence/ai-live.json`), Google Gemini API (`gemini-2.5-flash`) HTTP 200 và Ollama cục bộ (`qwen2.5:1.5b`) HTTP 200. Khi model trả lời thiếu hoặc sai số citation, ứng dụng vẫn chặn 503 để bảo đảm trích dẫn trung thực.

## Cấu hình và chạy

Đặt trong `.env` cục bộ, không gửi key qua chat/commit:

```dotenv
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=YOUR_OWN_NEW_KEY
OPENROUTER_MODEL=openrouter/free
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:1.5b
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash
AI_MMR_LAMBDA=0.7
AI_TIMEOUT_SECONDS=180
AI_USER_DAILY_LIMIT=20
AI_GLOBAL_DAILY_LIMIT=45
AI_COOLDOWN_SECONDS=10
```

```powershell
.\.venv\Scripts\python.exe -X utf8 -m flask --app wsgi db upgrade
.\.venv\Scripts\python.exe -X utf8 -m flask --app wsgi ai index-resources
.\.venv\Scripts\python.exe -X utf8 -m flask --app wsgi ai status
powershell -ExecutionPolicy Bypass -File scripts/run.ps1
```

Khởi động lại server sau khi đổi `.env`, không chạy hai server cùng cổng. Đăng nhập → **Trợ lý AI** → chọn nhà cung cấp (`openrouter`, `ollama`, `gemini` hoặc `demo`) → nhập câu hỏi → tick đồng ý gửi dữ liệu (chỉ bắt buộc với nhà cung cấp đám mây `openrouter` và `gemini`; không yêu cầu với `demo` và `ollama`) → Gửi.

`LLM_PROVIDER=demo` hoặc chọn demo trong form để chạy offline không cần key. Demo chỉ ghép trích đoạn nguyên văn, luôn gắn nhãn **[Chế độ demo – không dùng LLM]**. Khi provider lỗi, không tự đổi thành câu trả lời demo; người dùng phải chủ động chọn.

## Pipeline truy hồi & MMR Reranking

```text
Học liệu approved + file PDF/DOCX/PPTX
 → trích text và mô tả (không OCR, không đọc URL ngoài)
 → chunk 850 ký tự, overlap 120, giữ resource/revision/locator
 → ai_chunks trong MySQL, unique(resource_id, position)
 → BM25 bỏ dấu tiếng Việt (pool max(top_k*3, 12))
 → MMR Reranking (AI_MMR_LAMBDA=0.7, cosine tần suất từ thuần Python) → top 4 nguồn đa dạng
 → câu hỏi + context + system prompt giới hạn nguồn
 → LLM provider (OpenRouter Free / Ollama cục bộ / Gemini API)
 → kiểm citation và kiểm lại nguồn còn public
 → answer escape HTML + liên kết nguồn [1], [2]
```

**MMR Reranking (`app/ai/retrieval.py`)**: hàm `mmr_rerank(candidates, k, lambda_=0.7)` cân bằng giữa độ liên quan BM25 và độ đa dạng cosine trên tần suất từ (thuần Python `math`/`Counter`, không phụ thuộc thư viện ML nặng). Kết quả eval 12 câu mẫu giữ vững **Hit@3 = 1,0** và **MRR@3 = 1,0**, câu hỏi thời tiết ngoài nguồn trả rỗng. **Chưa có embeddings/semantic search** (đây là BM25 + MMR từ khóa, không gọi là vector/hybrid search).

Giới hạn: tối đa 250 chunk/resource, file text 100.000 ký tự; PDF 100 trang, PPTX 100 slide, DOCX 10.000 paragraph đầu; truy hồi tối đa 5.000 chunk theo id kèm lọc bỏ các đoạn có điểm BM25 dưới 45% điểm cao nhất để tránh nhiễu; context 4 đoạn 850 ký tự cộng metadata; câu hỏi 3–1200 ký tự. Hỗ trợ truyền tối đa **4 lượt ngữ cảnh hội thoại gần nhất** từ trình duyệt (lưu riêng theo từng tài khoản trong `sessionStorage`, đã lọc prompt injection ở máy chủ và không lưu lịch sử chat vào CSDL). Không có OCR hoặc streaming.

## Trợ lý gợi ý thẻ & tóm tắt nội dung (`/ai/suggest`)

- Module `app/ai/writing.py` cung cấp `suggest_tags(title, text, limit=5)` và `summarize_text(title, text, max_chars=240)` hoạt động **100% offline** bằng trích xuất từ khóa/bigram tiếng Việt–Anh và tóm tắt trích xuất câu quan trọng.
- Endpoint `POST /ai/suggest` (`@login_required`, bảo vệ CSRF của Flask-WTF) nhận form hoặc JSON (`title`, `text`/`description`/`body_source`), trả `200 {"data": {"tags": [...], "summary": "..."}}` (hoặc `400` nếu nội dung dưới 10 ký tự).
- Tích hợp trực tiếp trên biểu mẫu chia sẻ học liệu và bài viết (`app/templates/form.html` + `app/static/js/app.js`), chèn an toàn bằng `textContent`, có fallback `<noscript>`.

## Bộ lọc kiểm duyệt nội dung tự động sơ cấp (`app/ai/moderation.py`)

- Trả về `Verdict(label, reason)` với nhãn `OK`, `SPAM`, `TOXIC`, `PROMPT_INJECTION`, `PRIVATE_INFO`, `REVIEW` (`verdict.allowed == (label == "OK")`).
- `screen_text(text)` chạy offline phát hiện prompt injection/rò khóa API, spam URL/cụm từ rác, ngôn từ công kích và dữ liệu nhạy cảm cá nhân (SĐT Việt Nam 10 số, CCCD 12 số, email), đồng thời cho phép nội dung kỹ thuật/học liệu bình thường.
- Tích hợp trực tiếp vào `add_comment` (`app/services/resources.py`, chặn HTTP 400 nếu vi phạm) và hiển thị nhãn **Kiểm duyệt tự động** sơ bộ cho kiểm duyệt viên/quản trị viên trên trang chi tiết học liệu (`app/templates/resources/detail.html`).

## Đa nhà cung cấp LLM & An toàn

- **OpenRouter Free**: endpoint cố định HTTPS `https://openrouter.ai/api/v1/chat/completions`, không follow redirect, bắt buộc `OPENROUTER_MODEL=openrouter/free` (chặn paid fallback), yêu cầu `consent=True`.
- **Ollama cục bộ offline**: gọi `{OLLAMA_BASE_URL}/api/chat` (`stream: False`), trả `ollama/<model>`. Kiểm tra allowlist host chống SSRF (chỉ chấp nhận `127.0.0.1`, `localhost` và tên service Docker Compose `ollama`). Không gửi dữ liệu ra Internet nên không yêu cầu cloud consent. Hỗ trợ chạy nhanh bằng `docker compose --profile ai-local up`.
- **Gemini API**: gọi endpoint OpenAI-compatible `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions` bằng `GEMINI_API_KEY`, yêu cầu `consent=True`.
- **Đồng bộ & quyền**: không index pending/rejected/hidden/deleted; approve lập chỉ mục an toàn; edit/hide/delete gỡ chỉ mục trong cùng transaction; kiểm tra lại quyền public sau khi gọi LLM.
- **Hạn mức & dữ liệu**: cooldown 10 giây/user; 20 lần/user/ngày UTC; 45 lần/app/ngày UTC; `ai_quotas` chỉ lưu bộ đếm, không lưu lịch sử hội thoại. **Không nhập mật khẩu, API key hay thông tin cá nhân vào câu hỏi.**

## CLI / Test / Eval

```powershell
.\.venv\Scripts\python.exe -X utf8 -m flask --app wsgi ai rebuild
.\.venv\Scripts\python.exe -X utf8 -m pytest -q tests/test_ai.py tests/test_ai_chat.py tests/test_ai_design.py tests/test_ai_bonus.py
.\.venv\Scripts\python.exe -X utf8 scripts/eval_ai_retrieval.py
# Gọi provider THẬT một lần, chỉ chạy khi cần và đã có key:
.\.venv\Scripts\python.exe -X utf8 scripts/verify_ai_live.py
```

**100 ca AI pass** (31 `test_ai`, 27 `test_ai_chat`, 3 `test_ai_design`, 39 `test_ai_bonus`) cùng **8 ca giao diện/tích hợp mở rộng** (`test_bonus_ui`) bao phủ MMR reranking, ngữ cảnh hội thoại nhiều lượt, `/ai/suggest`, `screen_text`/`parse_verdict`, chặn bình luận spam/PII, huy hiệu kiểm duyệt tự động, Ollama SSRF/mock, Gemini consent/mock, OpenRouter free-only, quota, AJAX và HTML escape. Xem thêm `docs/TEST_RESULTS.md`.
