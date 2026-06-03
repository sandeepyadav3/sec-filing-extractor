from app.services.source_context import extract_context_lines


def test_extract_context_lines_surrounding_primary():
    document = "\n".join(
        [
            "Note 12 — Geographic information",
            "Long-lived assets by region:",
            "United States    $ 5,000",
            "Non-U.S.         $ 1,250",
            "Total            $ 6,250",
            "See accompanying notes.",
        ]
    )
    quote = "Non-U.S.         $ 1,250"

    lines = extract_context_lines(document, quote, context_before=1, context_after=1)

    assert len(lines) == 3
    assert lines[1].is_primary
    assert "1,250" in lines[1].text


def test_extract_context_lines_fallback_to_quote():
    lines = extract_context_lines("", "isolated quote")
    assert len(lines) == 1
    assert lines[0].is_primary
