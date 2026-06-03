from pathlib import Path

import fitz

from app.schemas.extraction import FIELD_KEYS, MetricValue
from app.schemas.source_preview import SourcePreviewLine, SourcePreviewResponse
from app.services.ingest import PDF_EXTENSIONS, extract_text_from_file
from app.services.source_context import extract_context_lines


def _metric_quote(metric: MetricValue) -> str:
    ctx = (metric.source_context or "").strip()
    if ctx:
        return ctx
    return (metric.source_snippet or "").strip()


def _search_needles(quote: str) -> list[str]:
    quote = quote.strip()
    if not quote:
        return []
    needles: list[str] = []
    seen: set[str] = set()

    def add(s: str) -> None:
        s = s.strip()
        if len(s) >= 6 and s not in seen:
            seen.add(s)
            needles.append(s)

    add(quote[:200])
    if len(quote) > 80:
        add(quote[:120])
        add(quote[:80])
    words = quote.split()
    for n in range(min(12, len(words)), 2, -1):
        add(" ".join(words[:n]))
    return needles


def _find_rect_on_page(page: fitz.Page, needles: list[str]) -> fitz.Rect | None:
    for needle in needles:
        rects = page.search_for(needle)
        if rects:
            return rects[0]
        compact = needle.replace(",", "").replace("$", "")
        if compact != needle:
            rects = page.search_for(compact)
            if rects:
                return rects[0]
    return None


def _expand_rect(rect: fitz.Rect, page: fitz.Page, *, vertical_factor: float = 5.0) -> fitz.Rect:
    height = max(rect.height * vertical_factor, 120)
    cy = (rect.y0 + rect.y1) / 2
    margin_x = 24
    expanded = fitz.Rect(
        max(page.rect.x0, rect.x0 - margin_x),
        max(page.rect.y0, cy - height / 2),
        min(page.rect.x1, rect.x1 + margin_x),
        min(page.rect.y1, cy + height / 2),
    )
    return expanded


def render_pdf_region(path: Path, quote: str, *, dpi: int = 144) -> bytes | None:
    needles = _search_needles(quote)
    if not needles:
        return None

    doc = fitz.open(path)
    try:
        if doc.is_encrypted:
            return None
        for page in doc:
            rect = _find_rect_on_page(page, needles)
            if rect is None:
                continue
            clip = _expand_rect(rect, page)
            pix = page.get_pixmap(dpi=dpi, clip=clip, alpha=False)
            return pix.tobytes("png")
        return None
    finally:
        doc.close()


def build_source_preview(
    file_path: Path,
    mime_type: str | None,
    metric: MetricValue,
) -> SourcePreviewResponse:
    quote = _metric_quote(metric)
    suffix = file_path.suffix.lower()
    is_pdf = suffix in PDF_EXTENSIONS or (mime_type and "pdf" in mime_type)

    lines: list[SourcePreviewLine] = []
    if quote:
        try:
            document_text = extract_text_from_file(file_path, mime_type)
            for row in extract_context_lines(document_text, quote):
                lines.append(SourcePreviewLine(text=row.text, is_primary=row.is_primary))
        except Exception:
            lines = [SourcePreviewLine(text=quote, is_primary=True)]

    image_available = bool(is_pdf and quote and file_path.is_file())
    return SourcePreviewResponse(
        lines=lines,
        image_available=image_available,
        quote=quote or None,
    )


def validate_field_key(field: str) -> None:
    if field not in FIELD_KEYS:
        raise ValueError(f"Unknown field: {field}")
