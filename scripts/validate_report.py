"""Render all pages from the real Word-exported PDF, measure chapter page range."""

import json
import re
from pathlib import Path

import pypdfium2 as pdfium
from docx import Document
from docx.oxml.ns import qn
from PIL import Image, ImageDraw
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/report"
path = OUT / "2374802010212_NguyenDuyKhang_TechHubLearning_BaoCao.pdf"
reader = PdfReader(path)
texts = [p.extract_text() or "" for p in reader.pages]
pdf = pdfium.PdfDocument(path)
render = OUT / "rendered"
render.mkdir(exist_ok=True)
for previous in render.glob("page-*.png"):
    previous.unlink()
thumbs = []
for i, page in enumerate(pdf):
    image = page.render(scale=1.3).to_pil()
    image.save(render / f"page-{i + 1:02}.png")
    image.thumbnail((330, 470))
    tile = Image.new("RGB", (350, 500), "#e7e7e7")
    tile.paste(image, ((350 - image.width) // 2, 20))
    ImageDraw.Draw(tile).text((15, 480), f"Page {i + 1}", fill="black")
    thumbs.append(tile)
sheet = Image.new("RGB", (4 * 350, ((len(thumbs) + 3) // 4) * 500), "#d5d5d5")
for i, tile in enumerate(thumbs):
    sheet.paste(tile, ((i % 4) * 350, (i // 4) * 500))
sheet.save(OUT / "contact-sheet.png")
start = None
end = None
for i, text in enumerate(texts, 1):
    normalized = re.sub(r"\s+", " ", text)
    if "1. GIỚI THIỆU ĐỀ TÀI" in normalized and "TechHub Learning giải quyết" in normalized:
        start = i
    if "5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN" in normalized and (
        "Đã hiện thực và kiểm chứng" in normalized
        or "Đã kiểm chứng core" in normalized
        or "Đồ án đã hoàn thành" in normalized
    ):
        end = i
    print(f"PAGE {i}: {normalized[:115]}")
docx = Document(OUT / "2374802010212_NguyenDuyKhang_TechHubLearning_BaoCao.docx")
section = docx.sections[0]
normal = docx.styles["Normal"]
defaults = docx.styles.element.xpath("w:docDefaults/w:rPrDefault/w:rPr")
default_font = defaults[0].find(qn("w:rFonts")) if defaults else None
default_size = defaults[0].find(qn("w:sz")) if defaults else None
body_spacings = []
in_main = False
for paragraph in docx.paragraphs:
    if paragraph.text == "1. GIỚI THIỆU ĐỀ TÀI":
        in_main = True
    elif paragraph.text == "TÀI LIỆU THAM KHẢO":
        in_main = False
    if in_main and paragraph.style.name == "Normal" and paragraph.text.strip():
        body_spacings.append(paragraph.paragraph_format.line_spacing)
data = {
    "total_pages": len(texts),
    "chapter_start_page": start,
    "chapter_end_page": end,
    "main_pages": end - start + 1 if start and end else None,
    "all_pages_rendered": len(thumbs),
    "instruction_page_removed": not any("XÓA trước khi nộp báo cáo" in t for t in texts),
    "page_size_cm": [round(section.page_width.cm, 2), round(section.page_height.cm, 2)],
    "body_font": normal.font.name
    or (default_font.get(qn("w:ascii")) if default_font is not None else None),
    "body_font_pt": normal.font.size.pt
    if normal.font.size
    else (int(default_size.get(qn("w:val"))) / 2 if default_size is not None else None),
    "main_body_line_spacing_1_5": bool(body_spacings)
    and all(value == 1.5 for value in body_spacings),
}
if data["main_pages"] is None or not 5 <= data["main_pages"] <= 10:
    raise RuntimeError(
        "Không xác định được độ dài chương1–5 hoặc vượt giới hạn5–10 trang: " + str(data)
    )
(OUT / "validation.json").write_text(
    json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
)
(OUT / "extracted.txt").write_text(
    "\n\n".join(f"PAGE {i + 1}\n{text}" for i, text in enumerate(texts)), encoding="utf-8"
)
print(json.dumps(data, ensure_ascii=False, indent=2))
