import base64
import io
from pathlib import Path
from zipfile import ZipFile
from defusedxml.ElementTree import fromstring
from pypdf import PdfReader


def paragraphs(stream):
    with ZipFile(stream) as archive:
        if archive.getinfo("word/document.xml").file_size > 5000000:
            raise ValueError()
        root = fromstring(archive.read("word/document.xml"))
        for i, p in enumerate(root.findall(".//{*}p"), 1):
            yield f"paragraph {i}", "".join(t.text or "" for t in p.findall(".//{*}t"))


def pages(stream):
    reader = PdfReader(stream, strict=True)
    if reader.is_encrypted or len(reader.pages) > 100:
        raise ValueError()
    for i, page in enumerate(reader.pages, 1):
        yield f"page {i}", page.extract_text()


def extract(name, payload):
    name = " ".join(name.split())[:200]
    if Path(name).suffix.lower() in (".png", ".jpg", ".jpeg"):
        from ocr import recognize
        return recognize(name,payload)
    parser = {".pdf": pages, ".docx": paragraphs}.get(Path(name).suffix.lower())
    if not parser:
        raise ValueError("Expected PDF or DOCX.")
    try:
        stream = io.BytesIO(base64.b64decode(payload, validate=True))
        lines = []
        skipped = []
        for location, text in parser(stream):
            value = " ".join(text.split())
            if value:
                lines.append(f"{name} · {location} | {value}")
            elif parser is pages:
                skipped.append(location)
    except Exception as exc:
        raise ValueError("Cannot read document. Check format, encryption and size limits.") from exc
    result = "\n".join(lines)
    if not lines:
        raise ValueError("No text found. Provide a text export or OCR transcript.")
    if len(result.encode()) > 180000:
        raise ValueError("Extracted text too long. Split the source into smaller sections.")
    return {"text": result, "skipped": skipped}
