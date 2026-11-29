"""Build or update the Word report preserving the lecturer's DOCX template styles/TOC."""

import argparse
import json
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET

from ai_report_content import content as ai_content
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.shared import Cm, Pt, RGBColor
from docx.text.paragraph import Paragraph
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/report"
LOGO = OUT / "vlu-logo.jpg"
TITLE = (
    "TECHHUB LEARNING — XÂY DỰNG HỆ THỐNG CHIA SẺ VÀ QUẢN LÝ HỌC LIỆU "
    "CÔNG NGHỆ THÔNG TIN BẰNG PYTHON FLASK VÀ MYSQL"
)

COVER_MEMBERS = [
    ("1", "2374802010212", "Nguyễn Duy Khang", "Kiến trúc Flask, MySQL, API, AI/RAG, Docker, kiểm thử"),
    ("2", "2174802010146", "Nguyễn Hoàng Phúc Nguyên", "Jinja2, Flask-WTF, kiểm duyệt, thống kê, báo cáo"),
]


def format_normal_paragraph(p, spacing=1.5, space_after=4, size=13, bold=False, italic=False):
    p.paragraph_format.line_spacing = spacing
    p.paragraph_format.space_after = Pt(space_after)
    for run in p.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.font.bold = bold if bold else run.font.bold
        run.font.italic = italic if italic else run.font.italic
        run.font.color.rgb = RGBColor(0, 0, 0)


def populate_rich_paragraph(p, text, spacing=1.5, space_after=4, size=13):
    """Fill a paragraph cleanly, styling '• Lead-in: body' bullets with bold lead-ins."""
    for child in list(p._p):
        if child.tag.endswith("}r"):
            p._p.remove(child)
    p.paragraph_format.line_spacing = spacing
    p.paragraph_format.space_after = Pt(space_after)
    if text.startswith("• "):
        p.paragraph_format.left_indent = Cm(0.55)
        p.paragraph_format.first_line_indent = Cm(-0.35)
        colon_idx = text.find(":", 2, 72)
        if colon_idx != -1:
            lead = p.add_run(text[: colon_idx + 1])
            lead.font.name = "Times New Roman"
            lead.font.size = Pt(size)
            lead.font.bold = True
            lead.font.color.rgb = RGBColor(0, 0, 0)
            rest = p.add_run(text[colon_idx + 1 :])
            rest.font.name = "Times New Roman"
            rest.font.size = Pt(size)
            rest.font.bold = False
            rest.font.color.rgb = RGBColor(0, 0, 0)
            return
    else:
        p.paragraph_format.left_indent = Cm(0)
        p.paragraph_format.first_line_indent = Cm(0)
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.bold = False
    run.font.italic = False
    run.font.color.rgb = RGBColor(0, 0, 0)


def after(paragraph, text=""):
    element = OxmlElement("w:p")
    paragraph._p.addnext(element)
    new = Paragraph(element, paragraph._parent)
    if text:
        populate_rich_paragraph(new, text)
    else:
        format_normal_paragraph(new)
    return new


def replace(paragraph, text):
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(text)


def set_cell_text(cell, value, size=12, spacing=1.3):
    cell.text = value
    for p in cell.paragraphs:
        p.paragraph_format.line_spacing = spacing
        p.paragraph_format.space_after = Pt(0)
        for run in p.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(size)
            run.font.italic = False
            run.font.color.rgb = RGBColor(0, 0, 0)


def table_rows(table, rows, size=12, spacing=1.35):
    prototype = deepcopy(table.rows[-1]._tr)
    while len(table.rows) > 1:
        table._tbl.remove(table.rows[-1]._tr)
    for values in rows:
        table._tbl.append(deepcopy(prototype))
        for cell, value in zip(table.rows[-1].cells, values):
            set_cell_text(cell, value, size=size, spacing=spacing)
    for row in table.rows:
        properties = row._tr.get_or_add_trPr()
        if not properties.xpath("w:cantSplit"):
            properties.append(OxmlElement("w:cantSplit"))


def compact_erd():
    names = [
        "roles",
        "users",
        "subjects",
        "categories",
        "posts",
        "resources",
        "resource_files",
        "tags",
        "resource_tags",
        "bookmarks",
        "comments",
        "downloads",
        "moderation_logs",
        "api_tokens",
        "ai_chunks",
        "ai_quotas",
    ]
    image = Image.new("RGB", (1600, 600), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 27)
    positions = {name: (25 + (i % 4) * 395, 20 + (i // 4) * 145) for i, name in enumerate(names)}
    for source, target in [
        ("users", "roles"),
        ("posts", "users"),
        ("resources", "users"),
        ("resources", "subjects"),
        ("resources", "categories"),
        ("resource_files", "resources"),
        ("resource_tags", "resources"),
        ("resource_tags", "tags"),
        ("bookmarks", "users"),
        ("bookmarks", "resources"),
        ("comments", "posts"),
        ("comments", "resources"),
        ("downloads", "resource_files"),
        ("moderation_logs", "resources"),
        ("api_tokens", "users"),
        ("ai_chunks", "resources"),
    ]:
        x, y = positions[source]
        a, b = positions[target]
        draw.line((x + 170, y + 90, a + 170, b), fill="#aabfb6", width=3)
    for name, (x, y) in positions.items():
        draw.rounded_rectangle(
            (x, y, x + 355, y + 95), 10, fill="#eaf4ee", outline="#28796b", width=2
        )
        draw.text((x + 15, y + 30), name, fill="#16352e", font=font)
    image.save(OUT / "erd-overview.png")


def build_texts():
    sqlite = ET.parse(ROOT / "docs/evidence/pytest-sqlite.xml").getroot().find("testsuite").attrib
    mysql = ET.parse(ROOT / "docs/evidence/pytest-mysql.xml").getroot().find("testsuite").attrib
    assert sqlite["failures"] == "0" and mysql["failures"] == "0"
    checks = len(json.loads((ROOT / "docs/evidence/http-client.json").read_text(encoding="utf-8")))
    cov_totals = json.loads((ROOT / "docs/evidence/coverage.json").read_text())["totals"]
    coverage = cov_totals["percent_covered"]
    cov_lines = cov_totals["covered_lines"]
    total_lines = cov_totals["num_statements"]
    cov_vn = f"{coverage:.2f}".replace(".", ",")
    ai_blocks = ai_content()
    texts = {
        "1.1. Mô tả bài toán": (
            "TechHub Learning giải quyết tình trạng học liệu CNTT phân tán trong nhiều nhóm trao đổi. "
            "Sinh viên cần tìm nhanh tài liệu theo môn/định dạng, người chia sẻ cần gợi ý thẻ/tóm tắt "
            "thuận tiện, còn kiểm duyệt viên cần sàng lọc chất lượng trước khi công khai và hỏi đáp AI có nguồn."
        ),
        "1.2. Mục tiêu và phạm vi": ai_blocks[32],
        "1.3. Công nghệ sử dụng": (
            "• Backend, CSDL & triển khai: Python 3.13, Flask 3.1.3, Flask-SQLAlchemy 3.1.1, Alembic, "
            "MySQL 8.0 (PyMySQL), Flask-Login, Flask-WTF, Flask-Mail, Waitress, pytest, Docker Compose [2].\n"
            "• Giao diện, tệp & mạng: Jinja2, Bootstrap 5.3.3, Chart.js 4.4.8, Matplotlib 3.11 (Agg), "
            "Markdown/bleach, pypdf/python-docx/python-pptx, requests, xml.etree.ElementTree và socket."
        ),
        "1.4. Phân công công việc trong nhóm": (
            "• Nguyễn Duy Khang (2374802010212 – 50%): Factory/7 Blueprint, MySQL 16 bảng, REST API, "
            "AI RAG (MMR, OpenRouter/Ollama/Gemini, gợi ý thẻ, lọc tự động), Docker và kiểm thử pytest.\n"
            "• Nguyễn Hoàng Phúc Nguyên (2174802010146 – 50%): Giao diện Jinja2/Bootstrap, Flask-WTF, xác "
            "thực tệp PDF/DOCX/PPTX, luồng kiểm duyệt/audit, Dashboard (Chart.js, CSV/PNG) và báo cáo."
        ),
        "2.1. Chức năng của hệ thống": (
            "• Khách (Guest): xem, tìm kiếm, lọc theo môn học/thẻ, phân trang và tải học liệu đã duyệt.\n"
            "• Thành viên (User): quản lý hồ sơ, CRUD bài viết/học liệu kèm gợi ý thẻ & tóm tắt AI, "
            "bookmark, bình luận (qua bộ lọc tự động sơ cấp) và hỏi đáp trợ lý AI trên nguồn đã duyệt.\n"
            "• Kiểm duyệt viên (Moderator): xem nhãn kiểm duyệt tự động sơ bộ, duyệt/từ chối/ẩn học liệu "
            "hoặc bình luận và tra cứu nhật ký kiểm duyệt.\n"
            "• Quản trị viên (Admin): quản lý tài khoản/vai trò, môn học, chuyên mục, thống kê toàn hệ "
            "thống (Chart.js, CSV/PNG) và kiểm tra kết nối TCP tới MySQL/SMTP."
        ),
        "2.2. Thiết kế cơ sở dữ liệu": ai_blocks[41],
        "2.3. Thiết kế giao diện": (
            "Luồng chính: Trang chủ → thư viện học liệu (tìm/lọc/phân trang) → chi tiết/tải tệp; "
            "đăng nhập → Dashboard cá nhân → chia sẻ học liệu (kèm nút gợi ý thẻ & tóm tắt) → hàng chờ "
            "kiểm duyệt và Trợ lý AI đa nhà cung cấp. Template base.html dùng kế thừa block và macro tái "
            "sử dụng cho form, thẻ học liệu, bình luận, phân trang; giao diện responsive tốt trên desktop "
            "và di động 390px (xem ảnh thực tế tại mục 4.1)."
        ),
        "3. XÂY DỰNG ỨNG DỤNG VỚI FLASK": (
            "Phần triển khai bám sát nội dung thực hành Flask chương 1–7 [2] kết hợp lập trình mạng, "
            "AI RAG và đóng gói container theo đúng nghiệp vụ chia sẻ học liệu TechHub."
        ),
        "3.1. Môi trường và cấu trúc dự án": ai_blocks[48],
        "3.2. Routes và xử lý nghiệp vụ": (
            "• Phân quyền & xác thực: route HTML dùng Flask-Login session với @login_required và @require_role; "
            "REST API dùng Bearer token ngẫu nhiên (lưu băm SHA-256, hạn 1 giờ, thu hồi ngay qua session_version).\n"
            "• Quy trình trạng thái: tải lên → pending (chỉ chủ sở hữu/kiểm duyệt xem được) → approve/reject; "
            "sửa metadata học liệu approved tự chuyển về pending; duyệt khóa hàng (with_for_update) và ghi audit."
        ),
        "3.3. Templates với Jinja2": (
            "Jinja2 truyền dữ liệu model và đối tượng phân trang với cơ chế autoescape chống XSS; chỉ nội "
            "dung Markdown đã làm sạch bằng bleach mới dùng bộ lọc safe. Macro hiển thị lỗi sát từng trường "
            "và giữ bộ lọc khi chuyển trang. Bootstrap 5.3.3 và Chart.js 4.4.8 đóng gói cục bộ kèm giấy phép; "
            "Dashboard xuất CSV UTF-8 BOM và PNG Matplotlib từ cùng nguồn số liệu theo phạm vi quyền."
        ),
        "3.4. Web Forms với Flask-WTF": (
            "Các lớp biểu mẫu kế thừa FlaskForm: RegisterForm kiểm tra username, email, mật khẩu tối thiểu "
            "10 ký tự; ResourceForm và PostForm xác thực metadata, tệp nhị phân thực và tích hợp nút gợi ý "
            "thẻ/tóm tắt qua CSRF. Mọi thao tác HTML thay đổi trạng thái đều bật CSRF; Blueprint API miễn "
            "CSRF riêng vì xác thực Bearer token. Các trường role, status và owner_id không nhận từ input công khai."
        ),
        "3.5. Cơ sở dữ liệu với Flask-SQLAlchemy": ai_blocks[56],
        "3.6. Gửi email với Flask-Mail": (
            "Luồng quên mật khẩu ký token bằng itsdangerous chứa user id và băm password_hash (hạn 30 phút, "
            "dùng một lần), đồng thời tăng session_version để thu hồi phiên và API token cũ. Flask-Mail tạo "
            "email văn bản và HTML; chế độ MAIL_BACKEND=console in liên kết khôi phục ra terminal để demo "
            "offline kèm kiểm thử record_messages. Đã chuẩn bị cấu hình SMTP qua .env nhưng chưa gửi SMTP thực."
        ),
        "3.7. Lập trình mạng và tích hợp API": (
            "• REST API nội bộ (/api/v1): chuẩn hóa JSON {data, meta} và {error}, hỗ trợ GET/POST/PATCH/DELETE "
            "đúng mã HTTP (200, 201, 204, 400, 401, 403, 404, 409, 413); scripts/demo_http_client.py dùng "
            "requests kiểm chứng 26 bước HTTP/JSON thực tế và ẩn token trong log [3].\n"
            "• Tích hợp API LLM đa nhà cung cấp: gọi HTTPS có API key tới OpenRouter (OPENROUTER_API_KEY, "
            "chỉ openrouter/free) và Gemini API (GEMINI_API_KEY, chuẩn OpenAI-compatible) qua requests có "
            "timeout và giới hạn phản hồi; hỗ trợ HTTP cục bộ tới Ollama kèm danh sách host an toàn "
            "(127.0.0.1, localhost, ollama) chống SSRF.\n"
            "• Phân tích XML & kiểm tra TCP: dùng xml.etree.ElementTree xác thực XML trong gói OOXML "
            "(DOCX/PPTX) và thư viện socket kiểm tra kết nối TCP tới MySQL/SMTP cấu hình sẵn (timeout 2 giây)."
        ),
        "3.8. Chức năng mở rộng của nhóm": ai_blocks[62],
        "4.1. Kết quả giao diện": (
            "Các hình dưới đây chụp trực tiếp từ ứng dụng TechHub Learning chạy với MySQL 8 trên localhost "
            "(không dựng mẫu), không lộ mật khẩu/token; trọn bộ 11 ảnh desktop và di động 390px lưu tại "
            "docs/report/screenshots."
        ),
        "4.2. Kiểm thử chức năng": (
            f"• Kiểm thử tự động pytest: đạt {sqlite['tests']}/{sqlite['tests']} ca trên SQLite và "
            f"{mysql['tests']}/{mysql['tests']} ca trên MySQL 8.0.46 (0 lỗi, 0 bỏ qua), độ phủ "
            f"{cov_vn}% ({cov_lines}/{total_lines} dòng); gồm 100 ca AI, 25 ca UI, 8 ca CSV/PNG và 7 ca Docker.\n"
            f"• Kiểm chứng thực tế: HTTP đạt {checks}/{checks} bước; Chrome E2E 41 lượt desktop/390px "
            "0 lỗi (giữ trang, cô lập tài khoản); eval 12 câu Hit@3=1,0, MRR@3=1,0; gọi thực OpenRouter/Gemini/Ollama 200; ZIP PASS."
        ),
        "5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN": ai_blocks[70].format(
            tests=sqlite["tests"], cov_vn=cov_vn
        ),
    }
    return texts


def make_screenshot_grid(doc, shots, col_width_cm=7.7, img_width_cm=7.3):
    rows = (len(shots) + 1) // 2
    grid = doc.add_table(rows=rows, cols=2)
    grid.autofit = False
    for index, (filename, caption, crop_height) in enumerate(shots):
        image = Image.open(OUT / "screenshots" / filename)
        if crop_height:
            image = image.crop((0, 0, image.width, min(image.height, crop_height)))
            crop_name = filename.replace(".png", "-crop.png")
            path = OUT / crop_name
            image.save(path)
        else:
            path = OUT / "screenshots" / filename
        cell = grid.cell(index // 2, index % 2)
        cell.width = Cm(col_width_cm)
        p0 = cell.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p0.paragraph_format.space_after = Pt(3)
        p0.add_run().add_picture(str(path), width=Cm(img_width_cm))
        p = cell.add_paragraph(caption)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        format_normal_paragraph(p, spacing=1.3, space_after=4, size=11, italic=True)
    for row in grid.rows:
        properties = row._tr.get_or_add_trPr()
        if not properties.xpath("w:cantSplit"):
            properties.append(OxmlElement("w:cantSplit"))
    return grid


def set_table_indent_and_widths(table, widths_cm, indent_cm):
    tbl_pr = table._tbl.tblPr
    for tag in ("w:tblW", "w:tblInd", "w:jc", "w:tblLayout"):
        for node in tbl_pr.xpath(tag):
            tbl_pr.remove(node)
    total_dxa = int(round(sum(widths_cm) * 567))
    tbl_w = OxmlElement("w:tblW")
    tbl_w.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}w", str(total_dxa))
    tbl_w.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}type", "dxa")
    tbl_pr.append(tbl_w)

    tbl_ind = OxmlElement("w:tblInd")
    tbl_ind.set(
        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}w",
        str(int(round(indent_cm * 567))),
    )
    tbl_ind.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}type", "dxa")
    tbl_pr.append(tbl_ind)

    tbl_layout = OxmlElement("w:tblLayout")
    tbl_layout.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}type", "fixed")
    tbl_pr.append(tbl_layout)

    grid = table._tbl.tblGrid
    if grid is not None:
        for child in list(grid):
            grid.remove(child)
        for w_cm in widths_cm:
            gc = OxmlElement("w:gridCol")
            gc.set(
                "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}w",
                str(int(round(w_cm * 567))),
            )
            grid.append(gc)

    for row in table.rows:
        for cell, w_cm in zip(row.cells, widths_cm):
            tc_pr = cell._tc.get_or_add_tcPr()
            for node in tc_pr.xpath("w:tcW"):
                tc_pr.remove(node)
            tc_w = OxmlElement("w:tcW")
            tc_w.set(
                "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}w",
                str(int(round(w_cm * 567))),
            )
            tc_w.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}type", "dxa")
            tc_pr.append(tc_w)


def update_cover(doc):
    # Preserve the ornate cover frame in P[00] (Group 634), side rails in P[01], and bottom bar in P[17].
    # Straighten left vertical rail (Straight Connector 757) symmetrically to match right rail (1.22cm from page edge).
    for d in doc.paragraphs[1]._p.xpath(".//w:drawing"):
        docpr = d.xpath(".//*[local-name()='docPr']")
        if docpr and docpr[0].attrib.get("name") == "Straight Connector 757":
            for ext in d.xpath(".//*[local-name()='extent']"):
                ext.set("cx", "0")
            for xfrm_ext in d.xpath(".//*[local-name()='ext']"):
                if "cx" in xfrm_ext.attrib and int(xfrm_ext.attrib["cx"]) < 150000:
                    xfrm_ext.set("cx", "0")
            for pos_off in d.xpath(".//*[local-name()='positionH']/*[local-name()='posOffset']"):
                pos_off.text = str(int(round(-1.78 * 360000)))

    # Center all cover paragraphs on physical page center (10.48cm) to compensate for asymmetric L=3cm/R=2cm margins.
    for idx, p in enumerate(doc.paragraphs[:17]):
        text = p.text.strip()
        has_frame = any(
            dp.attrib.get("name", "").startswith(("Group ", "Straight Connector", "Picture 111"))
            for dp in p._p.xpath(".//*[local-name()='docPr']")
        )
        if has_frame:
            continue
        if text == "(Chèn logo trường tại đây)" or (idx == 3 and p._p.xpath(".//w:drawing")):
            if LOGO.is_file():
                for child in list(p._p):
                    if child.tag.endswith("}r"):
                        p._p.remove(child)
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.left_indent = Cm(-0.52)
                p.paragraph_format.right_indent = Cm(0.52)
                p.paragraph_format.space_before = Pt(4)
                p.paragraph_format.space_after = Pt(4)
                p.add_run().add_picture(str(LOGO), width=Cm(3.4))
            continue

        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.left_indent = Cm(-0.52)
        p.paragraph_format.right_indent = Cm(0.52)

        if not text:
            # Compact empty spacers so the member table stays well clear of the bottom ornate floral corners.
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(2 if idx in (2, 14, 15) else 4)
        elif text.startswith("TECHHUB LEARNING"):
            replace(p, TITLE)
            p.paragraph_format.left_indent = Cm(-0.08)
            p.paragraph_format.right_indent = Cm(0.96)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(6)
        elif text.startswith("BÁO CÁO ĐỒ ÁN MÔN HỌC"):
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(4)
        elif text.startswith("TP. Hồ Chí Minh,"):
            replace(p, "TP. Hồ Chí Minh, tháng 11 năm 2026")
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(4)

    table_rows(doc.tables[0], COVER_MEMBERS, size=11.5, spacing=1.2)
    # Center 14.6cm table on ornate frame center (10.48cm): 10.48 - 7.30 - 3.00(left margin) = +0.18cm.
    set_table_indent_and_widths(doc.tables[0], [1.35, 3.25, 4.75, 5.25], indent_cm=0.18)


def rebuild_in_place(source_path, output_path):
    doc = Document(source_path)
    compact_erd()
    update_cover(doc)
    texts = build_texts()

    # Map heading text -> next normal body paragraph (preserving existing figures/tables).
    paragraphs = list(doc.paragraphs)
    for i, p in enumerate(paragraphs):
        key = p.text.strip()
        if key in texts and i + 1 < len(paragraphs):
            target = paragraphs[i + 1]
            # Remove any extra sibling body paragraphs previously split from a prior run.
            nxt = target._p.getnext()
            while nxt is not None and nxt.tag.endswith("}p"):
                nxt_p = Paragraph(nxt, target._parent)
                if (
                    nxt_p.style.name != "Normal"
                    or nxt_p._p.xpath(".//w:drawing")
                    or (
                        nxt_p.text.strip().startswith(("Hình ", "Bảng ", "Ghi chú:"))
                        and not nxt_p.text.strip().startswith("Hình 2.2 minh họa")
                    )
                ):
                    break
                after_nxt = nxt.getnext()
                nxt.getparent().remove(nxt)
                nxt = after_nxt
            parts = texts[key].split("\n")
            populate_rich_paragraph(
                target,
                parts[0],
                spacing=1.5,
                space_after=3 if len(parts) > 1 else 5,
                size=13,
            )
            cursor = target
            for idx, part in enumerate(parts[1:], 1):
                cursor = after(cursor, "")
                cursor.alignment = target.alignment
                populate_rich_paragraph(
                    cursor,
                    part,
                    spacing=1.5,
                    space_after=5 if idx == len(parts) - 1 else 3,
                    size=13,
                )

    # Keep clean chapter page breaks; avoid forced breaks inside Chapter 3.
    break_headings = {
        "1. GIỚI THIỆU ĐỀ TÀI",
        "2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG",
        "3. XÂY DỰNG ỨNG DỤNG VỚI FLASK",
        "4. KẾT QUẢ VÀ KIỂM THỬ",
        "4.2. Kiểm thử chức năng",
        "5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN",
        "TÀI LIỆU THAM KHẢO",
    }
    for p in doc.paragraphs:
        t = p.text.strip()
        if p.style.name in {"Heading 1", "Heading 2"}:
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(3)
        if t in break_headings:
            p.paragraph_format.page_break_before = True
        elif t == "3.5. Cơ sở dữ liệu với Flask-SQLAlchemy":
            p.paragraph_format.page_break_before = False
        elif t in {
            "Bảng 2.1. Mô tả các bảng dữ liệu (model SQLAlchemy)",
            "Bảng 4.1. Kết quả kiểm thử chức năng",
        }:
            p.paragraph_format.keep_with_next = True

    # Refresh references & appendix paragraphs cleanly.
    ref_replacements = {
        "[4]": ai_content()[76],
        "Phụ lục A.": (
            "Phụ lục A. Mã nguồn và chạy: GitHub https://github.com/HabitOfMyHeart/LapTrinhPythonNangCao-NguyenDuyKhang "
            "và gói ZIP sạch (không .venv/.env) kèm README.md, HUONG_DAN_CHAY.md, Dockerfile, docker-compose.yml. "
            "Windows: scripts/setup.ps1 rồi scripts/run.ps1; Docker: docker compose up --build. "
            "Truy cập http://127.0.0.1:5000; tài khoản demo trong .local/demo_accounts.json."
        ),
        "Phụ lục B.": (
            "Phụ lục B. Dữ liệu mẫu: database/schema.sql xuất từ migration; seed-demo tạo 12 học liệu "
            "PDF/DOCX/PPTX và 4 bài viết. ERD đầy đủ tại database/erd.drawio, erd.png; Use Case tại "
            "docs/usecase.drawio. Kiểm thử: pytest mặc định SQLite; RUN_MYSQL_TESTS=1 dùng techhub_test."
        ),
    }
    for p in doc.paragraphs:
        for prefix, value in ref_replacements.items():
            if p.text.strip().startswith(prefix):
                replace(p, value)
                format_normal_paragraph(p, spacing=1.5, space_after=4, size=13)
                if prefix == "Phụ lục A.":
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        if p.text.strip().startswith("Nguồn được phân biệt rõ") or p.text.strip().startswith(
            "Tài liệu tham khảo được trình bày"
        ):
            replace(
                p,
                "Tài liệu tham khảo theo chuẩn IEEE, đối chiếu chi tiết tại docs/SOURCE_AUDIT.md.",
            )
            format_normal_paragraph(p, spacing=1.5, space_after=4, size=13)

    # Refresh Model table (Table 2).
    table_rows(
        doc.tables[2],
        [
            ("Role, User", "id; role_id; username, email", "PK/FK; unique", "Role 1–n User"),
            ("Subject, Category", "id, name, slug", "PK; unique", "1–n Post / Resource"),
            ("Post, Resource", "author/owner_id; status", "PK/FK", "Nội dung và phân quyền"),
            ("ResourceFile", "resource_id; stored_name", "FK unique", "1–1 Resource"),
            ("Tag, ResourceTag", "resource_id, tag_id", "PK ghép / FK", "N–N học liệu – thẻ"),
            ("Bookmark, Comment", "user_id; đích nội dung", "PK/FK; CHECK", "Lưu và bình luận"),
            ("AiChunk, AiQuota", "resource_id; revision; key", "PK/FK; unique", "Truy hồi RAG và hạn mức"),
            (
                "Download, ModerationLog, ApiToken",
                "resource/user_id; token_hash",
                "PK/FK; unique",
                "Lượt tải, audit, xác thực API",
            ),
        ],
        size=12,
        spacing=1.2,
    )

    # Replace Section 4.1 screenshots cleanly.
    intro_41 = None
    heading_42 = None
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip() == "4.1. Kết quả giao diện":
            intro_41 = doc.paragraphs[i + 1]
        elif p.text.strip() == "4.2. Kiểm thử chức năng":
            heading_42 = p
            break
    node = intro_41._p.getnext()
    while node is not None and node is not heading_42._p:
        nxt = node.getnext()
        node.getparent().remove(node)
        node = nxt

    grid1 = make_screenshot_grid(
        doc,
        [
            ("01-home.png", "Hình 4.1. Trang chủ và thống kê công khai.", 1120),
            ("02-login.png", "Hình 4.2. Đăng nhập với Flask-WTF và CSRF.", None),
            ("03-search-pagination.png", "Hình 4.3. Lọc thẻ Python và phân trang.", None),
            ("04-upload.png", "Hình 4.4. Biểu mẫu chia sẻ kèm gợi ý AI.", 1220),
        ],
        col_width_cm=7.8,
        img_width_cm=7.4,
    )
    intro_41._p.addnext(grid1._tbl)

    page_break_p = OxmlElement("w:p")
    grid1._tbl.addnext(page_break_p)
    spacer = Paragraph(page_break_p, intro_41._parent)
    spacer.paragraph_format.page_break_before = True
    spacer.paragraph_format.space_after = Pt(2)
    spacer.paragraph_format.line_spacing = 1.0

    grid2 = make_screenshot_grid(
        doc,
        [
            (
                "08-dashboard.png",
                "Hình 4.5. Dashboard thống kê Chart.js và xuất CSV/PNG Matplotlib.",
                1600,
            ),
            (
                "10-ai-demo-citations.png",
                "Hình 4.6. Trợ lý AI đa nhà cung cấp (chế độ demo kèm nguồn).",
                1560,
            ),
        ],
        col_width_cm=7.8,
        img_width_cm=7.4,
    )
    spacer._p.addnext(grid2._tbl)
    note_p = OxmlElement("w:p")
    grid2._tbl.addnext(note_p)
    note = Paragraph(note_p, intro_41._parent)
    note.add_run(
        "Ghi chú: Hình 4.4 minh họa nút Gợi ý thẻ & tóm tắt offline (/ai/suggest); Hình 4.6 minh họa "
        "Trợ lý AI đa nhà cung cấp ở chế độ demo có trích dẫn và liên kết nguồn xác thực (sau lọc nhiễu BM25). "
        "Minh chứng gọi OpenRouter thực (HTTP 200) tách riêng tại docs/evidence/ai-live.json."
    )
    format_normal_paragraph(note, spacing=1.5, space_after=4, size=12, italic=True)

    # Update Test Results table (now 10 rows covering core + all 5 new features).
    test_table = doc.tables[-1]
    table_rows(
        test_table,
        [
            ("1", "Đăng ký, gán role", "role_id=admin", "Mặc định user; thực tế user", "Đạt"),
            ("2", "Tệp sai định dạng", "fake.pdf, ../escape.pdf", "Chặn 400; thực tế 400", "Đạt"),
            ("3", "Tải tệp chờ duyệt", "Khách truy cập pending", "Trả 404; thực tế 404", "Đạt"),
            ("4", "Duyệt rồi sửa lại", "Approve → PATCH", "Quay về pending; khách 404", "Đạt"),
            ("5", "Khôi phục mật khẩu", "Token hợp lệ / dùng lại", "Dùng một lần; sau đó chặn", "Đạt"),
            ("6", "HTTP REST CRUD", "GET/POST/PATCH/DELETE", "200 / 201 / 200 / 204", "Đạt"),
            ("7", "RAG / quota / AJAX", "Pending; consent; quota", "Không lộ private; 400 / 429", "Đạt"),
            ("8", "OpenRouter miễn phí", "Câu hỏi về CSRF", "HTTP 200; nguồn /resources/3", "Đạt live"),
            ("9", "Xuất CSV / PNG", "Phạm vi quyền, công thức", "Đúng quyền; PNG 1800×750", "Đạt"),
            (
                "10",
                "MMR / Gợi ý / Lọc / Multi-LLM / Docker",
                "/ai/suggest; spam/PII; Ollama/Gemini; Dockerfile",
                "Hit@3=1,0; chặn 400; SSRF ok; 54 ca mới",
                "Đạt",
            ),
        ],
        size=11,
        spacing=1.1,
    )

    doc.save(output_path)
    print(output_path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source",
        type=Path,
        default=OUT / "2374802010212_NguyenDuyKhang_TechHubLearning_BaoCao.docx",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUT / "2374802010212_NguyenDuyKhang_TechHubLearning_BaoCao.docx",
    )
    args = parser.parse_args()
    rebuild_in_place(args.source, args.output)


if __name__ == "__main__":
    main()
