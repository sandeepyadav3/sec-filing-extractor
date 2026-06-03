import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ContextLine:
    text: str
    is_primary: bool


def _collapse_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def find_quote_offset(haystack: str, quote: str) -> int | None:
    if not quote.strip():
        return None
    idx = haystack.find(quote)
    if idx >= 0:
        return idx
    norm_h = _collapse_ws(haystack).lower()
    norm_q = _collapse_ws(quote).lower()
    if len(norm_q) < 8:
        return None
    norm_idx = norm_h.find(norm_q)
    if norm_idx < 0:
        return None
    # Map approximate offset back to original by scanning
    pos = 0
    norm_pos = 0
    while pos < len(haystack) and norm_pos < norm_idx:
        if haystack[pos].isspace():
            while pos < len(haystack) and haystack[pos].isspace():
                pos += 1
            if norm_pos < len(norm_h) and norm_h[norm_pos].isspace():
                norm_pos += 1
        else:
            pos += 1
            norm_pos += 1
    return pos if pos < len(haystack) else None


def extract_context_lines(
    document_text: str,
    quote: str,
    *,
    context_before: int = 2,
    context_after: int = 2,
) -> list[ContextLine]:
    quote = quote.strip()
    if not quote:
        return []

    if not document_text.strip():
        return [ContextLine(text=quote, is_primary=True)]

    idx = find_quote_offset(document_text, quote)
    if idx is None:
        return [ContextLine(text=quote, is_primary=True)]

    line_start = document_text.rfind("\n", 0, idx) + 1
    line_end = document_text.find("\n", idx)
    if line_end < 0:
        line_end = len(document_text)

    all_lines = document_text.splitlines()
    primary_index = document_text[:line_start].count("\n")

    start = max(0, primary_index - context_before)
    end = min(len(all_lines), primary_index + context_after + 1)
    if not all_lines:
        return [ContextLine(text=quote, is_primary=True)]

    out: list[ContextLine] = []
    for i in range(start, end):
        line = all_lines[i].strip()
        if not line:
            continue
        out.append(ContextLine(text=line, is_primary=(i == primary_index)))
    return out or [ContextLine(text=quote, is_primary=True)]
