from pathlib import Path

from app.services.ingest import extract_text_from_file
from app.services.section import (
    extract_item8_excerpt,
    find_item8_bounds,
    trim_to_financial_sections,
)

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def test_trim_starts_near_item_8():
    path = FIXTURES / "sample_10k_excerpt.html"
    text = extract_text_from_file(path, "text/html")
    trimmed = trim_to_financial_sections(text, max_chars=50_000)
    assert trimmed.lower().find("item 8") < 500 or "financial statements" in trimmed.lower()[:500]


def test_toc_fixture_skips_item7_and_includes_tables():
    path = FIXTURES / "sample_10k_toc_item8.html"
    text = extract_text_from_file(path, "text/html")
    result = extract_item8_excerpt(text, max_chars=50_000)

    assert result.method == "item_bounds"
    assert result.item8_start is not None
    assert result.item8_end is not None
    excerpt_lower = result.text.lower()

    assert "2,500,000" in result.text or "2500000" in result.text.replace(",", "")
    assert "consolidated balance" in excerpt_lower or "balance sheet" in excerpt_lower
    assert "management's discussion" not in excerpt_lower
    assert "item 9" not in excerpt_lower[-500:]


def test_find_item8_bounds_excludes_toc_only():
    path = FIXTURES / "sample_10k_toc_item8.html"
    text = extract_text_from_file(path, "text/html")
    bounds = find_item8_bounds(text)
    assert bounds is not None
    start, end = bounds
    slice_text = text[start:end]
    assert "Total revenues" in slice_text or "total revenues" in slice_text.lower()
    assert "TABLE OF CONTENTS" not in slice_text[:200]


def test_extract_item8_returns_meta():
    path = FIXTURES / "sample_10k_excerpt.html"
    text = extract_text_from_file(path, "text/html")
    result = extract_item8_excerpt(text, max_chars=10_000)
    assert result.excerpt_chars > 0
    assert result.excerpt_chars == len(result.text)
