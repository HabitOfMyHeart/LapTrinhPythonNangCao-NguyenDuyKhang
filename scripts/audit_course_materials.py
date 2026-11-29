"""Inventory every supplied teaching file, including ZIP members, without executing examples.

Extraction is evidence of coverage, not a claim of human/AI semantic review.
Full extracted reference texts stay outside the distributable release.
"""

import argparse
import ast
import hashlib
import io
import json
import os
import re
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

import pypdfium2 as pdfium
from lxml import html

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/reference/course-2026-10-30"
TEXT_TYPES = {".py", ".sql", ".ui", ".toml", ".txt", ".md", ".css", ".js", ".json", ".ini", ".cfg", ".xml", ".mako", ".csv", ".example", ".gitignore"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    # Windows may reject the long book filenames without its extended path prefix.
    access_source = Path("\\\\?\\" + str(source)) if os.name == "nt" else source
    OUT.mkdir(parents=True, exist_ok=True)
    records = []
    seen = {}

    def inspect(name, data, origin):
        digest = hashlib.sha256(data).hexdigest()
        record = {"id": len(records) + 1, "path": name, "origin": origin,
                  "bytes": len(data), "sha256": digest}
        records.append(record)
        if digest in seen:
            record["same_content_as"] = seen[digest]
        else:
            seen[digest] = name
        suffix = Path(name).suffix.lower()
        text = None
        try:
            if suffix == ".zip":
                with zipfile.ZipFile(io.BytesIO(data)) as archive:
                    members = [item for item in archive.infolist() if not item.is_dir()]
                    record.update(status="archive_read", members=len(members))
                    for item in members:
                        inspect(name + "!" + item.filename, archive.read(item), "zip_member")
            elif suffix == ".pdf":
                pages = []
                with pdfium.PdfDocument(data) as reader:
                    for page in reader:
                        textpage = page.get_textpage()
                        try:
                            pages.append(textpage.get_text_range().replace("\r\n", "\n"))
                        finally:
                            textpage.close()
                            page.close()
                text = "\n\n".join(f"=== PAGE {i} ===\n{page}" for i, page in enumerate(pages, 1))
                record.update(pages=len(pages), empty_pages=[i for i, page in enumerate(pages, 1) if not page.strip()])
                record["page_characters"] = [len(page) for page in pages]
            elif suffix == ".docx":
                with zipfile.ZipFile(io.BytesIO(data)) as archive:
                    parts = [n for n in archive.namelist() if n.startswith("word/") and n.endswith(".xml")]
                    blocks = []
                    for part in parts:
                        tree = ET.fromstring(archive.read(part))
                        paragraphs = ["".join(n.text or "" for n in p.iter() if n.tag.endswith("}t")) for p in tree.iter() if p.tag.endswith("}p")]
                        if any(paragraphs):
                            blocks.append(f"=== {part} ===\n" + "\n".join(paragraphs))
                    text = "\n\n".join(blocks)
                    record["xml_parts_read"] = len(parts)
            elif suffix in {".html", ".htm"}:
                text = data.decode("utf-8-sig")
                if origin == "filesystem":
                    tree = html.fromstring(text)
                    for node in tree.xpath("//script|//style"):
                        node.drop_tree()
                    text = tree.text_content()
            elif suffix in TEXT_TYPES or Path(name).name in {".env", "Dockerfile", "LICENSE"}:
                text = data.decode("utf-8-sig")
            elif suffix in {".png", ".jpg", ".jpeg", ".gif", ".ico"}:
                from PIL import Image

                with Image.open(io.BytesIO(data)) as image:
                    record.update(status="image_metadata_read", image_format=image.format, dimensions=list(image.size))
                    image.verify()
                (OUT / f"{record['id']:04d}{suffix}").write_bytes(data)
            elif suffix == ".pyc":
                record.update(status="compiled_python_binary", header_hex=data[:16].hex())
            else:
                # Examples contain extensionless config, dotfiles, PEM and PO text too.
                text = data.decode("utf-8-sig")
                if "\x00" in text:
                    record["status"] = "unhandled_binary"
                    text = None
            if text is not None:
                target = OUT / f"{record['id']:04d}.txt"
                target.write_text(text, encoding="utf-8")
                record.update(status="text_extracted", characters=len(text), text_file=target.relative_to(ROOT).as_posix())
        except Exception as exc:
            record.update(status="read_error", error=f"{type(exc).__name__}: {exc}")

    for path in sorted(access_source.rglob("*")):
        if path.is_file():
            inspect(path.relative_to(access_source).as_posix(), path.read_bytes(), "filesystem")
    summary = {"source": source.name, "filesystem_files": sum(r["origin"] == "filesystem" for r in records),
               "zip_members": sum(r["origin"] == "zip_member" for r in records),
               "pdf_pages": sum(r.get("pages", 0) for r in records),
               "statuses": dict(Counter(r["status"] for r in records))}
    evidence = ROOT / "docs/evidence/course-materials-inventory.json"
    evidence.write_text(json.dumps({"summary": summary, "files": records}, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "index.txt").write_text("\n".join(f"{r['id']:04d} | {r['path']} | {r['status']} | pages={r.get('pages','-')} chars={r.get('characters','-')}" for r in records), encoding="utf-8")
    # Navigation aids for review. These are explicitly excerpts, not summaries of understanding.
    navigation = []
    for record in records:
        navigation.append(f"\n### {record['id']:04d} {record['path']}")
        if "same_content_as" in record:
            navigation.append("Byte-identical to: " + record["same_content_as"])
            continue
        if not record.get("text_file"):
            navigation.append(record["status"])
            continue
        text = (ROOT / record["text_file"]).read_text(encoding="utf-8")
        if record.get("pages"):
            for page, body in re.findall(r"=== PAGE (\d+) ===\n(.*?)(?=\n\n=== PAGE|\Z)", text, re.S):
                lines = [line.strip() for line in body.splitlines() if line.strip()]
                lines = [line for line in lines if not re.match(r"^(Nguyễn Thị Mỹ Linh|Lập trình Python nâng cao|Trang \d|\d+$)", line)]
                navigation.append(f"p{page}: " + " / ".join(lines)[:180])
        elif record["path"].endswith(".py"):
            try:
                tree = ast.parse(text)
                doc = ast.get_docstring(tree) or ""
                navigation.append(doc[:350])
                imports = [ast.unparse(n) for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
                names = [n.name for n in ast.walk(tree) if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))]
                navigation.append("Imports: " + "; ".join(imports))
                navigation.append("Definitions: " + ", ".join(names))
            except SyntaxError:
                navigation.append("Syntax needs review; excerpt: " + text[:700])
        else:
            navigation.append(re.sub(r"\s+", " ", text)[:700])
    (OUT / "navigation.txt").write_text("\n".join(navigation), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
