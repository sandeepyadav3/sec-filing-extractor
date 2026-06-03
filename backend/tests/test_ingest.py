from pathlib import Path

import pytest

from app.services.ingest import extract_text_from_file

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def test_extract_html_fixture():
    path = FIXTURES / "sample_10k_excerpt.html"
    text = extract_text_from_file(path, "text/html")
    assert "ITEM 8" in text.upper() or "item 8" in text.lower()
    assert "Total revenues" in text or "total revenues" in text.lower()
    assert "Cash and cash equivalents" in text or "cash and cash equivalents" in text.lower()
