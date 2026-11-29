# Đánh giá AI/RAG

## Retrieval local — ĐÃ CHẠY
- 12 câu hỏi tiếng Việt, expected source là 12 học liệu seed tự biên soạn.
- BM25 có bỏ dấu, không embedding/semantic search; top3 tài liệu khác nhau.
- **Hit@3 = 1.0000; MRR@3 = 1.0000.**
- Câu ngoài nguồn (thời tiết sao Hỏa) không có kết quả: **True**.
- Chi tiết câu hỏi/rank/score: `docs/evidence/ai-retrieval-eval.json`.

Đây là bộ eval nhỏ trên dữ liệu demo, không chứng minh khả năng tổng quát hay chất lượng trả lời của LLM. Không gán điểm này cho model OpenRouter.

## LLM thật
Xem `docs/evidence/ai-live.json`: chỉ ghi PASS khi gọi provider thật thành công, có actual_model và dẫn nguồn hợp lệ hoặc trả lời kiến thức chung có nhãn **Ngoài học liệu**. Test mock chỉ kiểm hợp đồng, không phải minh chứng model thật. HTTP401 từ khóa không hợp lệ phải được ghi BLOCKED; không tự chuyển demo rồi gọi là AI thật.
