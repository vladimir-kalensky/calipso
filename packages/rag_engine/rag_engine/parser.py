from pydantic import BaseModel


class ParsedDocument(BaseModel):
    text: str
    metadata: dict = {}


def parse_document(content: bytes, filename: str, content_type: str) -> ParsedDocument:
    """Extract text from a document based on its type."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext == "pdf" or content_type == "application/pdf":
        return _parse_pdf(content, filename)
    if ext in ("docx", "doc") or "wordprocessingml" in content_type:
        return _parse_docx(content, filename)
    if ext in ("txt", "md", "csv", "json", "py", "js", "ts", "html", "xml", "yaml", "yml"):
        return _parse_text(content, filename)
    if content_type.startswith("text/"):
        return _parse_text(content, filename)

    return ParsedDocument(
        text=content.decode("utf-8", errors="replace"),
        metadata={"filename": filename, "parser": "fallback"},
    )


def _parse_pdf(content: bytes, filename: str) -> ParsedDocument:
    from io import BytesIO

    from pypdf import PdfReader

    reader = PdfReader(BytesIO(content))
    pages = [page.extract_text() or "" for page in reader.pages]
    return ParsedDocument(
        text="\n\n".join(pages),
        metadata={"filename": filename, "parser": "pdf", "pages": len(pages)},
    )


def _parse_docx(content: bytes, filename: str) -> ParsedDocument:
    from io import BytesIO

    from docx import Document

    doc = Document(BytesIO(content))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return ParsedDocument(
        text="\n\n".join(paragraphs),
        metadata={"filename": filename, "parser": "docx"},
    )


def _parse_text(content: bytes, filename: str) -> ParsedDocument:
    return ParsedDocument(
        text=content.decode("utf-8", errors="replace"),
        metadata={"filename": filename, "parser": "text"},
    )
