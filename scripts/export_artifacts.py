"""Generate schema, ERD, editable draw.io diagrams and dependency lock from actual code."""

import json
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def diagram(path, nodes, edges, columns=4):
    from PIL import Image, ImageDraw, ImageFont

    path.parent.mkdir(parents=True, exist_ok=True)
    mx = ET.Element("mxfile", host="app.diagrams.net")
    page = ET.SubElement(mx, "diagram", name=path.stem)
    graph = ET.SubElement(page, "mxGraphModel", page="1", pageWidth="1800", pageHeight="1400")
    root = ET.SubElement(graph, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")
    positions = {}
    heights = {}
    row_y = 40
    for start in range(0, len(nodes), columns):
        row = nodes[start : start + columns]
        row_height = max(100, *(75 + len(lines) * 22 for _, _, lines in row))
        for index, (key, _, lines) in enumerate(row):
            positions[key] = (35 + index * 410, row_y)
            heights[key] = 75 + len(lines) * 22
        row_y += row_height + 60
    graph.set("pageHeight", str(max(1400, row_y)))
    for i, (key, title, lines) in enumerate(nodes):
        x, y = positions[key]
        cell = ET.SubElement(
            root,
            "mxCell",
            id=key,
            value=title + "\n" + "\n".join(lines),
            style="rounded=1;whiteSpace=wrap;html=0;fillColor=#e8f3ef;strokeColor=#147d71;fontSize=15;align=left;spacing=12;",
            vertex="1",
            parent="1",
        )
        ET.SubElement(
            cell,
            "mxGeometry",
            x=str(x),
            y=str(y),
            width="350",
            height=str(heights[key]),
            **{"as": "geometry"},
        )
    for i, (source, target, label) in enumerate(edges):
        cell = ET.SubElement(
            root,
            "mxCell",
            id="edge" + str(i),
            value=label,
            source=source,
            target=target,
            edge="1",
            parent="1",
            style="edgeStyle=orthogonalEdgeStyle;endArrow=block;strokeColor=#718e84;fontSize=11;",
        )
        ET.SubElement(cell, "mxGeometry", relative="1", **{"as": "geometry"})
    ET.ElementTree(mx).write(path, encoding="utf-8", xml_declaration=True)
    image = Image.new("RGB", (columns * 410 + 20, row_y), "white")
    draw = ImageDraw.Draw(image)
    regular = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 17)
    bold = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 21)
    for source, target, label in edges:
        x, y = positions[source]
        a, b = positions[target]
        draw.line((x + 175, y + heights[source], a + 175, b), fill="#bdcfc6", width=2)
    for key, title, lines in nodes:
        x, y = positions[key]
        draw.rounded_rectangle(
            (x, y, x + 350, y + heights[key]), radius=12, fill="#eef6f1", outline="#147d71", width=2
        )
        draw.text((x + 16, y + 14), title, font=bold, fill="#163b37")
        for j, line in enumerate(lines):
            draw.text((x + 16, y + 50 + j * 22), line, font=regular, fill="#36594f")
    image.save(path.with_suffix(".png"))


def main():
    from app import create_app
    from app.extensions import db

    database = ROOT / "database"
    database.mkdir(exist_ok=True)
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "flask", "--app", "wsgi", "db", "upgrade", "--sql"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    (database / "schema.sql").write_text(
        "-- Generated from Alembic migration history; MySQL 8, utf8mb4.\n" + result.stdout,
        encoding="utf-8",
    )
    freeze = subprocess.run(
        [sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True, check=True
    )
    (ROOT / "requirements.txt").write_text(freeze.stdout, encoding="utf-8")
    app = create_app()
    with app.app_context():
        mmd = ["erDiagram"]
        nodes = []
        edges = []
        for table in db.metadata.sorted_tables:
            mmd.append("    " + table.name + " {")
            for column in table.columns:
                flag = " PK" if column.primary_key else (" FK" if column.foreign_keys else "")
                typename = str(column.type).split("(")[0].replace(" ", "_")
                mmd.append(f"        {typename} {column.name}{flag}")
                for fk in column.foreign_keys:
                    edges.append((table.name, fk.column.table.name, column.name))
            mmd.append("    }")
            important = [
                f"{c.name} " + ("PK" if c.primary_key else "FK" if c.foreign_keys else str(c.type))
                for c in table.columns
            ]
            nodes.append(
                (
                    table.name,
                    table.name,
                    important,
                )
            )
        for source, target, label in edges:
            one_file = source == "resource_files" and label == "resource_id"
            child = "o|" if one_file else "o{"
            mmd.append(f'    {target} ||--{child} {source} : "{label}"')
        (database / "erd.mmd").write_text("\n".join(mmd), encoding="utf-8")
        diagram(database / "erd.drawio", nodes, edges)
        version = db.session.scalar(db.text("SELECT VERSION()"))
        stats = {
            table.name: db.session.scalar(db.select(db.func.count()).select_from(table))
            for table in db.metadata.sorted_tables
        }
        (ROOT / "docs/evidence/runtime.json").write_text(
            json.dumps({"python": sys.version, "mysql": version, "table_counts": stats}, indent=2),
            encoding="utf-8",
        )
    diagram(
        ROOT / "docs/usecase.drawio",
        [
            (
                "guest",
                "Khách",
                ["Xem / tìm / lọc học liệu", "Phân trang, xem bài viết", "Tải học liệu approved"],
            ),
            (
                "user",
                "Thành viên",
                [
                    "Đăng ký / đăng nhập",
                    "CRUD bài / học liệu",
                    "Lưu, bình luận",
                    "Hồ sơ, đổi / khôi phục mật khẩu",
                    "Hỏi đáp RAG + OpenRouter free",
                ],
            ),
            (
                "moderator",
                "Kiểm duyệt viên",
                ["Toàn quyền thành viên", "Duyệt / từ chối / ẩn", "Ẩn bình luận", "Xem nhật ký"],
            ),
            (
                "admin",
                "Quản trị viên",
                [
                    "Toàn quyền kiểm duyệt",
                    "Quản lý role / khóa tài khoản",
                    "CRUD môn học / chuyên mục",
                    "Thống kê / kiểm tra TCP",
                ],
            ),
        ],
        [
            ("user", "guest", "kế thừa"),
            ("moderator", "user", "kế thừa"),
            ("admin", "moderator", "kế thừa"),
        ],
        columns=2,
    )
    print("Exported SQL, ERD (Mermaid/draw.io/PNG), use case, runtime evidence, requirements lock.")


if __name__ == "__main__":
    main()
