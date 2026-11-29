# Ca kiểm thử

Mục tiêu >=25 test là tiêu chuẩn nội bộ, không phải số lượng do giảng viên quy định. Mọi test tự động có assertion trong `tests/`, kết quả JUnit ở `docs/evidence/pytest-*.xml`. Mỗi lần chạy dùng dữ liệu fixture riêng; không kiểm thử phá dữ liệu production.

| Mã | Kịch bản / đầu vào | Kỳ vọng | Test chính |
|---|---|---|---|
| TC01 | Đăng ký NewUser, email viết hoa, mật khẩu hợp lệ | Chuẩn hóa, hash, role user dù gửi role_id=3 | test_register_and_public_role_injection |
| TC02 | Username/email đã tồn tại | Hiện lỗi, không thêm user | test_duplicate_register |
| TC03 | Password ngắn / email sai | Validation không tạo user | test_invalid_register |
| TC04 | Login đúng/sai, logout, guest dashboard | Đúng vào dashboard; sai hiện lỗi; guest redirect | test_login_logout_redirect |
| TC05 | next=https://evil hoặc //evil hoặc backslash | Chỉ redirect nội bộ /dashboard | test_no_open_redirect |
| TC06 | Thiếu/đúng CSRF ở login/logout | Thiếu400, đúng302 | test_csrf_required_and_valid |
| TC07 | Sửa hồ sơ và đổi password hiện tại sai/đúng | Sai không đổi; đúng thu hồi phiên/token | test_profile_password_invalidates_tokens |
| TC08 | Email reset Flask-Mail capture | Có recipient/text/HTML, link dùng một lần | test_mail_reset_capture_single_use |
| TC09 | Token reset bị sửa/hết hạn | Không xác minh được, HTTP400 | test_reset_expired_invalid |
| TC10 | Email không tồn tại | Không lộ tài khoản, không có message | test_unknown_email_no_message |
| TC11 | Token Bearer hết hạn/revoke | DB chỉ hash, token cũ401 | test_token_hash_expiry_revocation |
| TC12 | Có cookie nhưng không Bearer khi gọi API ghi | 401, không dùng cookie làm API auth | test_cookie_is_not_api_auth |
| TC13 | Admin khóa/đổi role người khác; tự hạ quyền | User bị khóa, token cũ401; self-change400 | test_admin_lock_role_and_self_protection |
| TC14 | PDF/DOCX/PPTX thật được tạo bằng thư viện | 201, pending, metadata checksum, guest404 | test_real_upload_formats |
| TC15 | Pending → approve → search → download | User approve403; moderator200; tệp tải thật; HEAD không đếm | test_full_moderation_download_search_cycle |
| TC16 | Reject thiếu lý do/có lý do; owner sửa | Thiếu400; rejected có reason; sửa pending | test_reject_reason_and_resubmit |
| TC17 | Sửa approved bởi người khác/chủ | Người khác403; chủ sửa → pending; guest không tải | test_edit_approved_private_again |
| TC18 | Moderator ẩn approved; owner cố sửa để công khai lại | Hidden không public, owner sửa403 | test_hide_cannot_bypass_by_owner |
| TC19 | Approve lại học liệu đã approved | 409, không ghi quyết định lỗi thời | test_invalid_transition |
| TC20 | Xóa resource đã có file | Soft-delete, unlink bytes, mọi detail404 | test_soft_delete_removes_bytes |
| TC21 | .exe, giả PDF/DOCX, ../escape.pdf, C:\\bad.pdf, rỗng | 400, không tạo resource | test_reject_bad_file |
| TC22 | Thiếu tệp / tệp lớn hơn giới hạn cấu hình | 400 / 413 JSON đúng | test_missing_file_and_oversize |
| TC23 | PATCH status/owner/download_count/FK giả | 400, owner/status không bị thay | test_api_mass_assignment |
| TC24 | Bookmark lặp hai lần, bỏ lưu | Chỉ một PK ghép; xóa thành công | test_bookmark_idempotent_and_scope |
| TC25 | Comment chứa script; người lạ/moderator ẩn | HTML escape; lạ403; moderator204 | test_comments_escape_permissions |
| TC26 | Dashboard sau upload/download/bookmark | Count khớp bảng thật và scope | test_dashboard_matches_downloads |
| TC27 | File metadata có nhưng bytes mất | Download404, không tăng log | test_missing_physical_file_not_counted |
| TC28 | Lọc title/type/tag/subject, per_page1/page2, private | Total2 chỉ approved, không lộ email/hash/path | test_pagination_filters_private_and_no_leaks |
| TC29 | Post API CRUD; Markdown script; người khác sửa/xóa | HTML sạch; owner/admin-only, 201/200/204 | test_api_post_crud_xss_owner |
| TC30 | Post bản nháp | Public404, owner200, public list không thấy | test_private_post_not_exposed |
| TC31 | Payload list/thiếu trường/bool sai/author injection | 400 | test_invalid_post_payload |
| TC32 | HTML post CRUD, comment và resource workflow | Form → DB → template hoạt động đủ, xóa comment liên quan | test_html_post_crud_comments; test_html_resource_workflow |
| TC33 | Taxonomy trùng/đang được sử dụng | Unique/FK trả409; create/edit/delete hợp lệ | test_taxonomy_crud_duplicate_in_use |
| TC34 | Student/moderator gọi trang admin | 403; admin200 | test_admin_only_pages |
| TC35 | Comment không có đích | CHECK bị DB chặn; nhận đúng lỗi driver | test_comment_exactly_one_target_constraint |
| TC36 | Body Unicode dài chứa emoji | Lưu nguyên nội dung, MySQL MEDIUMTEXT không tràn | test_long_unicode_post_mysql_capacity |
| TC37 | Mọi trang chính, trang không có, health | 200/404 và JSON error đúng | test_all_main_pages_and_json_errors |
| TC38 | Seed-demo hai lần trên DB test | Không tăng bảng/file, không đổi mật khẩu demo | test_seed_idempotent_real_files_and_passwords |
| TC39 | CLI create-admin hợp lệ/trùng/password yếu | Tạo admin thật; trùng/yếu thất bại | test_create_admin_cli_and_duplicate |
| TC40 | CLI mail-demo user có/không tồn tại | Capture message, console nhãn đúng; missing error | test_mail_demo_cli_capture |
| TC41 | Guest/student/admin tải CSV/PNG; query `user_id` | Guest302; student chỉ học liệu mình; admin toàn hệ thống; đã xóa bị loại | test_reports_require_login; test_report_scope_and_deleted_resources |
| TC42 | Nhãn CSV bắt đầu `=`, tiếng Việt; PNG rỗng/có dữ liệu; múi giờ; định dạng lạ | Formula được vô hiệu hóa; PNG thật có metadata; giờ Việt Nam đúng; 404 | test_csv_formula_label...; test_png_is_real_image...; test_vietnam_time...; test_report_links... |
| TC43 | Hỏi kiến thức chung ngoài học liệu; model tự trả “không đủ dữ liệu” | AI thật trả lời, mode `general`, không có source giả; model tự chối được retry một lần | test_general_question_is_answered_and_labelled; test_general_retry_when_model_refuses; test_uncited_answer_with_hits_is_labelled_general |
| TC44 | Chat AJAX trả fragment | 200 JSON, HTML được escape, không lặp layout | test_async_chat_returns_escaped_exchange |
| TC45 | Provider lỗi khi chat AJAX | Thông điệp hành động được, không lộ key/chi tiết nội bộ | test_async_chat_keeps_provider_error_actionable; test_openrouter_embedded_errors_are_sanitized |
| TC46 | Thiếu login/CSRF/consent hoặc dữ liệu sai | 401/400, không gọi provider | test_async_chat_requires_login_and_csrf; test_async_chat_validates_before_provider_call |
| TC47 | Phản hồi malformed, reasoning quá dài | Fail-safe, không lộ reasoning; lỗi ngân sách rõ ràng | test_openrouter_malformed_responses_fail_safely; test_reasoning_budget_and_no_reasoning_disclosure; test_reasoning_token_exhaustion_has_specific_error |
| TC48 | Giao diện chat giữ hợp đồng form | Provider/consent đúng thứ tự, nhãn trạng thái và privacy | test_studio_preserves_form_contract_and_consent_order; test_studio_preserves_provider_status_and_privacy |
| TC49 | UI desktop/mobile và thư viện | Nav accessible, card biên tập, filter/pagination, bookmark/comment | test_design.py; test_library_design.py |

Do parametrization,40 nhóm core ở trên tạo61 ca; thêm31 ca `tests/test_ai.py`,26 ca `tests/test_ai_chat.py`,3 ca `tests/test_ai_design.py`,17 ca giao diện/thư viện và8 ca `tests/test_reports.py`, tổng **146 trường hợp pytest mỗi backend**.

## Ca AI bổ sung

Chunk Unicode/overlap/bounds; extract PDF/DOCX/PPTX thật; index idempotent/rebuild/purge; pending và stale chunk không truy hồi; edit/hide/delete gỡ index; lỗi index không hỏng approve/download; demo có nhãn và link nguồn thật; injection/key không gọi provider; câu hỏi không có nguồn vẫn trả lời chung có nhãn; model tự chối được retry; consent bắt buộc/auth/CSRF; mock OpenRouter trả actual_model; sai số citation bị chặn; nguồn thu hồi trong lúc generation bị loại; quota/cooldown/global limit; wire payload free-only, không redirect/paid fallback;401/402/403/429/502/timeout/config sai không lộ key; HTML response escape. Nhóm `test_ai_chat.py` bổ sung fragment AJAX, fallback không JavaScript, lỗi provider lồng nhau, response malformed, ngân sách reasoning và không lộ reasoning. Test mock không thay bằng chứng live `evidence/ai-live.json`.

## Kiểm tra ngoài pytest

- `scripts/demo_http_client.py`: 26 bước HTTP thật với requests, có binary download, bad payload, auth403/401/404, revoke, login CSRF và TCP MySQL từ trang admin. Log che raw token.
- `scripts/capture_browser.py`: Chrome CDP viewport390px, DOM không tràn ngang, ảnh thật trang chủ/thư viện và dashboard Chart.js; ảnh dashboard mới có nút tải CSV/PNG. Đã xem ảnh sau chụp, không coi frame trống là minh chứng.
- `scripts/verify_report_exports.py`: đăng nhập student/admin thật, tải 4 tệp CSV/PNG qua HTTP, kiểm BOM/scope/attachment/no-store, metadata PNG Matplotlib; lưu `docs/evidence/report-exports*.{json,csv,png}`.
- `scripts/export_report.ps1` + `validate_report.py`: Word cập nhật TOC, xuất PDF thật qua thư mục tạm; render toàn bộ trang và đo phần chương1–5.
- `scripts/package_release.py --smoke`: scan secret/CRC, giải nén source sạch, migration/seed hai lần với database test MySQL và login có CSRF. Dùng venv đã cài thật; không khẳng định đã cài lại tất cả packages từ Internet lần nữa.

Chưa kiểm thử tải lớn, fuzzing PDF, SMTP live, hosting Internet; AI đã kiểm thử mock và một lượt live nhưng không bảo đảm free model luôn ổn định. Không che thiếu sót bằng test skip.
