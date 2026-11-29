# REST API v1

Base `http://127.0.0.1:5000/api/v1`. Production phải dùng HTTPS. Header `Accept: application/json`; write JSON dùng `Content-Type: application/json`, upload dùng multipart. HTTP client thật: `python -X utf8 scripts/demo_http_client.py`.

Success: `{"data": ...}`; list thêm `"meta":{"page":1,"per_page":9,"total":12,"pages":2}`. Error: `{"error":{"code":400,"message":"..."}}`. HTTP status 200 đọc/sửa, 201 tạo, 204 xóa/revoke; 400 payload, 401 token, 403 quyền, 404 không có hoặc private, 409 unique/transition, 413 dung lượng. Không trả stack/file path/hash/email trong public data.

## Xác thực

`POST /auth/tokens` JSON `{"username":"student_demo","password":"<mật khẩu local>"}` → 201 `{"data":{"token":"...","token_type":"Bearer","expires_in":3600}}`. Chỉ trả raw token lúc cấp, lưu SHA256 ở DB. Gửi `Authorization: Bearer <token>`; cookie đăng nhập web không thay thế token.

`DELETE /auth/tokens/current` → 204, gọi lại /me với token →401. Đổi mật khẩu/khóa user/đổi role thu hồi token cũ qua session_version. `GET /me` → id, username, full_name, role (cần token).

## Endpoint thực tế

| Method | Path | Quyền / dữ liệu |
|---|---|---|
| GET | /health | Public; SELECT 1, status và dialect DB |
| GET | /subjects, /categories | Public; id/name/slug, phân trang |
| GET | /posts | Public, chỉ published |
| GET | /posts/{id} | Published hoặc owner/admin |
| POST | /posts | Token; title, body_source, subject_id, category_id, is_published tùy chọn (bool) |
| PATCH | /posts/{id} | Owner/admin; một phần các trường trên |
| DELETE | /posts/{id} | Owner/admin; xóa bài + comment |
| GET | /resources | Public list chỉ approved và chưa xóa |
| GET | /resources/{id} | Approved, owner hoặc moderator/admin |
| POST | /resources | Token; multipart title, description, subject_id, category_id, tags, file |
| PATCH | /resources/{id} | Owner/admin; JSON metadata, sửa → pending; hidden chỉ admin |
| DELETE | /resources/{id} | Owner/admin; soft-delete + xóa file |
| GET | /resources/{id}/download | Cùng quyền đọc; response binary, không JSON |
| POST / DELETE | /resources/{id}/bookmarks | Token; approved; 204, thêm/xóa idempotent tuần tự |
| GET | /resources/{id}/comments | Approved; phân trang, bỏ hidden |
| POST | /resources/{id}/comments | Token; JSON `{"body":"Nội dung"}` (1–2000 ký tự) |
| DELETE | /comments/{id} | Tác giả/moderator/admin; ẩn bình luận |
| GET | /moderation/pending | Moderator/admin; phân trang |
| POST | /moderation/{id}/approve | Moderator/admin; JSON `{}` hoặc reason |
| POST | /moderation/{id}/reject | Moderator/admin; JSON reason bắt buộc |
| POST | /moderation/{id}/hide | Moderator/admin; approved → hidden, reason bắt buộc |
| POST | /ai/ask | Bearer; JSON question, provider=demo/openrouter, consent=true nếu cloud; quota/citation |

API quản lý taxonomy/users không triển khai write; thao tác quản trị ở HTML form CSRF. Comment bài viết có HTML route; API comment tập trung resource.

## Filter/pagination

- List: `page` >=1, `per_page` 1–50. Page vượt phạm vi trả data rỗng và metadata tổng.
- Resources: `q` title/description, `subject_id`, `category_id`, `type=pdf|docx|pptx`, `tag` tên chính xác, `sort=downloads` hoặc mặc định mới nhất.
- Posts: `q` title/body, `subject_id`, `category_id`.
- Ví dụ `/resources?q=Flask&subject_id=1&per_page=1&page=2`.
- List public luôn approved, kể cả khi gửi token. Pending riêng xem bằng endpoint moderation hoặc detail có quyền; không nhận status tùy ý để lách.

## Upload / sửa

```python
with open('bai-giang.pdf', 'rb') as f:
    r = requests.post(base + '/resources', headers={'Authorization': 'Bearer ' + token},
        data={'title': 'Bài giảng Flask', 'description': 'Hướng dẫn App Factory và Blueprint.',
              'subject_id': 1, 'category_id': 1, 'tags': 'python, flask'},
        files={'file': ('bai-giang.pdf', f, 'application/pdf')}, timeout=15)
    print(r.status_code, r.json())
```

`PATCH /resources/{id}` chỉ cho title/description/subject_id/category_id/tags; không thay file. Trường lạ (owner_id/status/download_count) trả 400, không silently trust. Tối đa 8 tags x40 ký tự; title3–200, description10–10000, body_source10–30000. PDF phải parse được, OOXML phải có cấu trúc đúng; reject zip bomb/macro cơ bản, không thay thế antivirus.

Luồng mẫu và JSON thật (token đã che): `docs/evidence/http-client.json`.

## Chatbot RAG

`POST /ai/ask` với `{"question":"Flask-WTF bảo vệ CSRF như thế nào?","provider":"openrouter","consent":true}`. Không gửi API key trong payload; server đọc .env. Model cố định `openrouter/free`, không nhận model/URL từ khách.

200 data chứa text, mode, actual model hoặc null, sources (number/resource_id/title/location/url/snippet/score). `demo` là trích đoạn không LLM; `no_source` chỉ dùng cho demo khi không có đoạn phù hợp (gợi ý chọn AI thật); `general` là AI thật trả lời kiến thức chung, không có citation và có nhãn rõ; `refused` khi injection/nguồn thay đổi. Consent sai/thiếu400, chưa auth401, quota429, config/provider/citation sai số503. Không tự fallback demo/paid. Link/số dẫn nguồn do server kiểm; không lộ pending dù owner hỏi. Xem AI_RAG.md.

## Tải báo cáo từ dashboard (giao diện web)

Hai đường dẫn tuyệt đối dùng **session đăng nhập web**:

| Method | Path | Response |
|---|---|---|
| GET | `/dashboard/report.csv` | 200 `text/csv; charset=utf-8`, attachment UTF-8 BOM; cột `Nhóm,Chỉ tiêu,Giá trị` |
| GET | `/dashboard/report.png` | 200 `image/png`, attachment; hai biểu đồ Matplotlib trạng thái học liệu và top 5 môn |

Khách chưa đăng nhập → 302 tới login. Thành viên chỉ xuất thống kê học liệu của mình; moderator/admin xem phạm vi toàn hệ thống theo policy dashboard. Học liệu đã xóa bị loại. Query `user_id` không đổi phạm vi. CSV có phạm vi và thời điểm xuất (giờ Việt Nam), nhãn bắt đầu bằng ký tự công thức được vô hiệu hóa trước khi mở bằng spreadsheet. Không xuất nội dung học liệu/email/mật khẩu. Phản hồi `Cache-Control: no-store`; dữ liệu rỗng vẫn tải được và PNG ghi rõ chưa có dữ liệu.
