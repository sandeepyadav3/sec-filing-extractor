from pathlib import Path

from bs4 import BeautifulSoup

HTML_EXTENSIONS = {".html", ".htm"}
PDF_EXTENSIONS = {".pdf"}


class IngestError(Exception):
    pass


def _extract_html(content: bytes) -> str:
    soup = BeautifulSoup(content, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    lines = [ln.strip() for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def _extract_pdf(path: Path) -> str:
    import fitz  # pymupdf

    doc = fitz.open(path)
    if doc.is_encrypted:
        doc.close()
        raise IngestError("PDF is encrypted and cannot be read")
    parts: list[str] = []
    for page in doc:
        parts.append(page.get_text("text", sort=True))
    doc.close()
    return "\n".join(parts)


def extract_text_from_file(path: Path, mime_type: str | None) -> str:
    suffix = path.suffix.lower()
    if suffix in HTML_EXTENSIONS or (mime_type and "html" in mime_type):
        return _extract_html(path.read_bytes())
    if suffix in PDF_EXTENSIONS or (mime_type and "pdf" in mime_type):
        return _extract_pdf(path)
    raise IngestError(f"Unsupported file type: {suffix or mime_type}")
