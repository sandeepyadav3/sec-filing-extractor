from dataclasses import dataclass
from pathlib import Path

from app.config import settings
from app.schemas.extraction import ExtractionResult, FinancialsDocument
from app.schemas.extraction_meta import ExtractionMeta
from app.services.extract import extract_financials
from app.services.ingest import IngestError, extract_text_from_file


@dataclass(frozen=True)
class DocumentTextResult:
    text: str
    raw_doc_chars: int
    excerpt_chars: int
    truncated: bool


def run_document_ingest(file_path: Path, mime_type: str | None) -> DocumentTextResult:
    """Ingest full PDF/HTML text for LLM (capped by max_llm_chars)."""
    raw_text = extract_text_from_file(file_path, mime_type)
    if not raw_text.strip():
        raise IngestError("No text could be extracted from the document")

    raw_doc_chars = len(raw_text)
    truncated = raw_doc_chars > settings.max_llm_chars
    text = raw_text[: settings.max_llm_chars] if truncated else raw_text

    result = DocumentTextResult(
        text=text,
        raw_doc_chars=raw_doc_chars,
        excerpt_chars=len(text),
        truncated=truncated,
    )
    _print_document_text(file_path, result)
    return result


def _print_document_text(file_path: Path, result: DocumentTextResult) -> None:
    """Print document text sent to LLM (visible in uvicorn terminal)."""
    print(f"\n=== LLM document text: {file_path.name} ===", flush=True)
    print(
        f"raw_doc_chars={result.raw_doc_chars} sent_chars={result.excerpt_chars} "
        f"truncated={result.truncated} max_llm_chars={settings.max_llm_chars}",
        flush=True,
    )
    if result.truncated:
        print(
            "[document] WARNING: using first max_llm_chars only — "
            "content after the cut is not sent to the LLM",
            flush=True,
        )
    print("--- document begin ---", flush=True)
    print(result.text, flush=True)
    print(f"--- document end ({result.excerpt_chars} chars) ---\n", flush=True)


def document_to_meta(result: DocumentTextResult) -> ExtractionMeta:
    return ExtractionMeta(
        section="full_document",
        excerpt_chars=result.excerpt_chars,
        truncated=result.truncated,
    )


def run_llm_extraction(
    document_text: str,
    company_name: str,
    ticker: str | None,
) -> FinancialsDocument:
    result: ExtractionResult = extract_financials(
        document_text,
        company_name=company_name,
        ticker=ticker,
    )
    return FinancialsDocument.from_extraction(result, settings.openai_model)
