import hashlib
import re

from flask import current_app

from ..extensions import db
from ..models import AiChunk, Resource
from ..services.storage import file_path

MAX_TEXT = 100_000


def chunk_text(text, size=850, overlap=120):
    if size < 50 or not 0 <= overlap < size:
        raise ValueError("Invalid chunking configuration")
    text = re.sub(r"[ \t]+", " ", text.replace("\x00", "")).strip()[:MAX_TEXT]
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start + size // 2, end)
            if boundary > start:
                end = boundary
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end == len(text):
            break
        start = max(start + 1, end - overlap)
    return chunks


def extract_segments(resource):
    """Bounded text extraction. No OCR, external URLs, execution or LLM calls."""
    yield "Mô tả học liệu", resource.title + "\n" + resource.description
    path = file_path(resource.file)
    if not path.is_file():
        return
    used = 0
    extension = resource.file.extension
    if extension == "pdf":
        from pypdf import PdfReader

        reader = PdfReader(path)
        if reader.is_encrypted:
            return
        for number, page in enumerate(reader.pages[:100], 1):
            text = (page.extract_text() or "")[: MAX_TEXT - used]
            if text.strip():
                yield f"Trang {number}", text
            used += len(text)
            if used >= MAX_TEXT:
                break
    elif extension == "docx":
        from docx import Document

        document = Document(path)
        buffer = []
        for paragraph in document.paragraphs[:10000]:
            text = paragraph.text[: MAX_TEXT - used]
            buffer.append(text)
            used += len(text)
            if used >= MAX_TEXT:
                break
        yield "Văn bản DOCX (không xác định trang)", "\n".join(buffer)
    elif extension == "pptx":
        from pptx import Presentation

        for number, slide in enumerate(list(Presentation(path).slides)[:100], 1):
            text = "\n".join(shape.text for shape in slide.shapes if shape.has_text_frame)[
                : MAX_TEXT - used
            ]
            if text.strip():
                yield f"Slide {number}", text
            used += len(text)
            if used >= MAX_TEXT:
                break


def revision(resource):
    text = resource.title + "\n" + resource.description + "\n" + resource.file.checksum_sha256
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def remove_index(resource_id):
    """Called inside the same transaction as revoking resource visibility."""
    db.session.execute(db.delete(AiChunk).where(AiChunk.resource_id == resource_id))


def index_resource(resource):
    if resource.status != "approved" or resource.deleted_at:
        remove_index(resource.id)
        db.session.commit()
        return 0
    version = revision(resource)
    existing = db.session.scalar(db.select(AiChunk).where(AiChunk.resource_id == resource.id))
    if existing and existing.revision == version:
        return 0
    prepared = []
    try:
        for locator, text in extract_segments(resource):
            prepared.extend((locator, chunk) for chunk in chunk_text(text))
    except Exception:
        # A corrupt/unextractable document must not prevent approved metadata search.
        prepared = [
            ("Mô tả học liệu", chunk)
            for chunk in chunk_text(resource.title + "\n" + resource.description)
        ]
        current_app.logger.warning("AI extraction unavailable for resource id=%s", resource.id)
    remove_index(resource.id)
    for position, (locator, text) in enumerate(prepared[:250]):
        db.session.add(
            AiChunk(
                resource_id=resource.id,
                position=position,
                text=text,
                locator=locator,
                revision=version,
            )
        )
    db.session.commit()
    return min(len(prepared), 250)


def safe_index_resource(resource):
    try:
        return index_resource(resource)
    except Exception:
        db.session.rollback()
        current_app.logger.warning("AI indexing failed; core resource operation preserved.")
        return 0


def index_resources(rebuild=False):
    if rebuild:
        db.session.execute(db.delete(AiChunk))
        db.session.commit()
    # Purge withdrawn sources even if a change was made outside the service layer.
    eligible = db.select(Resource.id).where(
        Resource.status == "approved", Resource.deleted_at.is_(None)
    )
    db.session.execute(db.delete(AiChunk).where(AiChunk.resource_id.not_in(eligible)))
    db.session.commit()
    count = 0
    ids = db.session.scalars(eligible.order_by(Resource.id)).all()
    for id in ids:
        count += safe_index_resource(db.session.get(Resource, id))
    return {"resources": len(ids), "new_chunks": count}
