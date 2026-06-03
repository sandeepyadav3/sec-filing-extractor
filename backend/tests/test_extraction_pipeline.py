from pathlib import Path
from unittest.mock import patch

import pytest

from app.config import settings
from app.services.extraction_pipeline import DocumentTextResult, run_document_ingest


def test_run_document_ingest_sends_full_text_when_under_cap(tmp_path):
    text = "Short 10-K body with ITEM 8 and revenue tables."
    html = tmp_path / "short.html"
    html.write_text(text, encoding="utf-8")

    result = run_document_ingest(html, "text/html")

    assert result.text == text
    assert result.raw_doc_chars == len(text)
    assert result.truncated is False


def test_run_document_ingest_truncates_from_start_when_over_cap(tmp_path):
    padding = "a" * (settings.max_llm_chars + 1000)
    suffix = "ITEM 8 FINANCIAL STATEMENTS"
    html = tmp_path / "long.html"
    html.write_text(padding + suffix, encoding="utf-8")

    result = run_document_ingest(html, "text/html")

    assert result.truncated is True
    assert result.excerpt_chars == settings.max_llm_chars
    assert result.text == (padding + suffix)[: settings.max_llm_chars]
    assert "ITEM 8" not in result.text


@patch("app.services.extraction_pipeline.extract_text_from_file")
def test_run_document_ingest_returns_document_text_result(mock_extract, tmp_path):
    mock_extract.return_value = "ingested document text"
    path = tmp_path / "fake.pdf"
    path.write_bytes(b"%PDF")

    result = run_document_ingest(path, "application/pdf")

    assert isinstance(result, DocumentTextResult)
    assert result.text == "ingested document text"
