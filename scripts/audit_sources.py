"""Extract only reference text, without copying teaching code into the product."""

import re
import zipfile
from html import unescape
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent
OUT = ROOT / "docs/reference"
OUT.mkdir(parents=True, exist_ok=True)
lines = []
for name in ["SlideBaiGiang_Python_NangCao.zip", "BaiTapThucHanh.zip", "microblog-main.zip"]:
    p = SOURCE / name
    with zipfile.ZipFile(p) as z:
        lines.append(f"{name}: {p.stat().st_size} bytes; {len(z.namelist())} entries")
        (OUT / (p.stem + "_inventory.txt")).write_text("\n".join(z.namelist()), encoding="utf-8")
        if name.startswith("Slide"):
            for item in z.namelist():
                if item.endswith(".pptx"):
                    import io

                    with zipfile.ZipFile(io.BytesIO(z.read(item))) as ppt:
                        text = []
                        for slide in ppt.namelist():
                            if re.match(r"ppt/slides/slide\d+.xml$", slide):
                                tree = ET.fromstring(ppt.read(slide))
                                text.append(
                                    " ".join(
                                        n.text or "" for n in tree.iter() if n.tag.endswith("}t")
                                    )
                                )
                        (OUT / (Path(item).stem + ".txt")).write_text(
                            "\n".join(text), encoding="utf-8"
                        )
sample = SOURCE / "Mau_DO_AN"
for p in sample.iterdir():
    lines.append(f"Mau_DO_AN/{p.name}: {p.stat().st_size} bytes")
    if p.suffix == ".docx":
        with zipfile.ZipFile(p) as z:
            tree = ET.fromstring(z.read("word/document.xml"))
            text = [
                "".join(n.text or "" for n in para.iter() if n.tag.endswith("}t"))
                for para in tree.iter()
                if para.tag.endswith("}p")
            ]
            (OUT / "report_template.txt").write_text("\n".join(text), encoding="utf-8")
    elif p.suffix == ".html":
        text = re.sub(
            r"<(script|style)\b[^>]*>.*?</\1>", "", p.read_text(encoding="utf-8"), flags=re.S
        )
        text = unescape(re.sub(r"<[^>]+>", " ", text))
        text = re.sub(r"[ \t]+", " ", text)
        (OUT / (p.stem + ".txt")).write_text(text, encoding="utf-8")
    elif p.suffix == ".zip":
        with zipfile.ZipFile(p) as z:
            (OUT / (p.stem + "_inventory.txt")).write_text(
                "\n".join(z.namelist()), encoding="utf-8"
            )
            for item in z.namelist():
                if item.endswith(("README.md", "rag.py", "llm.py", "requirements.txt")):
                    (OUT / (p.stem + "_" + item.replace("/", "_"))).write_bytes(z.read(item))
(OUT / "inventory.txt").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
