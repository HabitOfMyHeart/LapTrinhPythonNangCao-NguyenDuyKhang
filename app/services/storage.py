import hashlib
import io
import uuid
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from flask import abort, current_app
from pypdf import PdfReader

from ..models import ResourceFile

MIMES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}


def validate_file(upload):
    if not upload or not upload.filename:
        abort(400, description="Vui lòng chọn tệp học liệu.")
    name = upload.filename
    if any(c in name for c in ("/", "\\", ":", "\x00")) or name.startswith(".") or len(name) > 200:
        abort(400, description="Tên tệp không an toàn.")
    extension = Path(name).suffix.lower().lstrip(".")
    if extension not in MIMES:
        abort(400, description="Chỉ nhận PDF, DOCX và PPTX.")
    data = upload.read(current_app.config["MAX_FILE_SIZE"] + 1)
    if len(data) > current_app.config["MAX_FILE_SIZE"]:
        abort(413, description="Tệp vượt giới hạn 10 MB.")
    if not data:
        abort(400, description="Tệp rỗng.")
    try:
        if extension == "pdf":
            if not data.startswith(b"%PDF-"):
                raise ValueError()
            reader = PdfReader(io.BytesIO(data), strict=True)
            if reader.is_encrypted or not len(reader.pages):
                raise ValueError()
        else:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                infos = z.infolist()
                if len(infos) > 2000 or sum(i.file_size for i in infos) > 40 * 1024 * 1024:
                    raise ValueError()
                if any(
                    i.flag_bits & 1
                    or ".." in Path(i.filename).parts
                    or i.filename.startswith("/")
                    or i.filename.lower().endswith(("vbaproject.bin", ".exe"))
                    for i in infos
                ):
                    raise ValueError()
                root = "word/document.xml" if extension == "docx" else "ppt/presentation.xml"
                ET.fromstring(z.read(root))
                types = ET.fromstring(z.read("[Content_Types].xml"))
                expected = (
                    "wordprocessingml.document.main+xml"
                    if extension == "docx"
                    else "presentationml.presentation.main+xml"
                )
                if not any(expected in e.attrib.get("ContentType", "") for e in types):
                    raise ValueError()
    except Exception:
        abort(400, description="Nội dung tệp không đúng định dạng hoặc tệp hỏng/mã hóa.")
    return data, name, extension


def save_file(upload):
    data, name, extension = validate_file(upload)
    stored = uuid.uuid4().hex + "." + extension
    path = Path(current_app.config["UPLOAD_FOLDER"]) / stored
    path.write_bytes(data)
    return ResourceFile(
        original_name=name,
        stored_name=stored,
        mime_type=MIMES[extension],
        extension=extension,
        size_bytes=len(data),
        checksum_sha256=hashlib.sha256(data).hexdigest(),
    )


def file_path(file):
    root = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
    path = (root / file.stored_name).resolve()
    if path.parent != root:
        abort(404)
    return path
