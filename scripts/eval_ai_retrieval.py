"""Evaluate local retrieval against 12 self-authored seed resources. No LLM/network."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

CASES = [
    (
        "Flask Application Factory và Blueprint tổ chức ứng dụng như thế nào?",
        "Tổng quan Flask và Application Factory",
    ),
    (
        "Khóa chính và khóa ngoại bảo đảm toàn vẹn dữ liệu như thế nào?",
        "Thiết kế cơ sở dữ liệu quan hệ",
    ),
    ("Flask-WTF bảo vệ CSRF cho biểu mẫu như thế nào?", "Biểu mẫu an toàn với Flask-WTF"),
    ("HTTP GET POST PATCH DELETE và JSON có tác dụng gì?", "HTTP REST API và JSON"),
    (
        "PDF DOCX PPTX được kiểm tra định dạng và lưu tệp như thế nào?",
        "Xử lý tệp và kiểm tra định dạng",
    ),
    ("SQLAlchemy Alembic migration quản lý thay đổi schema ra sao?", "SQLAlchemy và migration"),
    ("Flask-Login quản lý session và mật khẩu Werkzeug ra sao?", "Quản lý phiên đăng nhập"),
    (
        "SMTP Flask-Mail và token khôi phục mật khẩu hoạt động thế nào?",
        "SMTP và khôi phục mật khẩu",
    ),
    ("Pytest fixture và Flask test client dùng để làm gì?", "Kiểm thử ứng dụng với pytest"),
    ("Jinja2 kế thừa template base và macro như thế nào?", "Jinja2 và kế thừa template"),
    ("Transaction commit rollback có tác dụng gì?", "Transaction và toàn vẹn dữ liệu"),
    ("Socket TCP timeout kiểm tra kết nối dịch vụ như thế nào?", "Socket và kiểm tra dịch vụ"),
]


def main():
    from app import create_app
    from app.ai.indexing import index_resources
    from app.ai.retrieval import retrieve
    from app.extensions import db
    from app.models import Resource

    app = create_app()
    with app.app_context():
        index_resources()
        rows = []
        for question, title in CASES:
            expected = db.session.scalar(
                db.select(Resource).where(
                    Resource.title == title,
                    Resource.status == "approved",
                    Resource.deleted_at.is_(None),
                )
            )
            if not expected:
                raise RuntimeError("Missing approved seed resource: " + title)
            hits = retrieve(question, top_k=3)
            rank = next((i for i, h in enumerate(hits, 1) if h.resource_id == expected.id), None)
            rows.append(
                {
                    "question": question,
                    "expected_title": title,
                    "expected_resource_id": expected.id,
                    "rank_at_3": rank,
                    "retrieved": [
                        {"resource_id": h.resource_id, "title": h.title, "score": h.score}
                        for h in hits
                    ],
                }
            )
        result = {
            "retrieval": "BM25, accent folding, no embeddings; approved resources only",
            "questions": len(rows),
            "hit_at_3": sum(r["rank_at_3"] is not None for r in rows) / len(rows),
            "mrr_at_3": sum(1 / r["rank_at_3"] if r["rank_at_3"] else 0 for r in rows) / len(rows),
            "no_source_weather": not retrieve("Nhiệt độ thời tiết sao Hỏa hôm nay bao nhiêu?"),
            "cases": rows,
        }
        (ROOT / "docs/evidence/ai-retrieval-eval.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        summary = f"""# Đánh giá AI/RAG

## Retrieval local — ĐÃ CHẠY
- 12 câu hỏi tiếng Việt, expected source là 12 học liệu seed tự biên soạn.
- BM25 có bỏ dấu, không embedding/semantic search; top3 tài liệu khác nhau.
- **Hit@3 = {result["hit_at_3"]:.4f}; MRR@3 = {result["mrr_at_3"]:.4f}.**
- Câu ngoài nguồn (thời tiết sao Hỏa) không có kết quả: **{result["no_source_weather"]}**.
- Chi tiết câu hỏi/rank/score: `docs/evidence/ai-retrieval-eval.json`.

Đây là bộ eval nhỏ trên dữ liệu demo, không chứng minh khả năng tổng quát hay chất lượng trả lời của LLM. Không gán điểm này cho model OpenRouter.

## LLM thật
Xem `docs/evidence/ai-live.json`: chỉ ghi PASS khi gọi provider thật thành công, có actual_model và dẫn nguồn hợp lệ hoặc trả lời kiến thức chung có nhãn **Ngoài học liệu**. Test mock chỉ kiểm hợp đồng, không phải minh chứng model thật. HTTP401 từ khóa không hợp lệ phải được ghi BLOCKED; không tự chuyển demo rồi gọi là AI thật.
"""
        (ROOT / "docs/AI_EVAL_RESULTS.md").write_text(summary, encoding="utf-8")
        print(
            json.dumps(
                {k: v for k, v in result.items() if k != "cases"}, ensure_ascii=False, indent=2
            )
        )


if __name__ == "__main__":
    main()
