import re
from dataclasses import dataclass
from typing import Literal

_ITEM8_START_PATTERNS = [
    r"item\s*8[\.\s\-–—]*\s*financial\s+statements",
    r"item\s*8[\.\s\-–—]*\s*financial\s+statements\s+and\s+supplementary\s+data",
    r"item\s*8\b",
]

_ITEM_END_PATTERNS = [
    r"item\s*9[abc]?\b",
    r"item\s*9\b",
    r"item\s*10\b",
    r"item\s*15\b",
]

_FINANCIAL_HEADERS = [
    r"consolidated\s+statements?\s+of\s+operations",
    r"consolidated\s+balance\s+sheets?",
    r"consolidated\s+statements?\s+of\s+cash\s+flows?",
    r"statements?\s+of\s+operations",
    r"balance\s+sheets?",
]

_FINANCIAL_SIGNALS = [
    r"consolidated",
    r"balance\s+sheet",
    r"statements?\s+of\s+operations",
    r"in\s+thousands",
    r"in\s+millions",
    r"\(\s*in\s+thousands",
]

_KEYWORD_WINDOW = 5_000
_HEADER_WINDOW = 30_000

ExtractionMethod = Literal["item_bounds", "header_fallback"]


@dataclass
class Item8ExcerptResult:
    text: str
    method: ExtractionMethod
    item8_start: int | None
    item8_end: int | None
    excerpt_chars: int
    truncated: bool = False


def _find_all_starts(text: str, patterns: list[str]) -> list[int]:
    lower = text.lower()
    starts: list[int] = []
    for pat in patterns:
        for m in re.finditer(pat, lower):
            starts.append(m.start())
    return sorted(set(starts))


def _has_financial_signals(slice_text: str, window: int = _KEYWORD_WINDOW) -> bool:
    sample = slice_text[:window].lower()
    hits = sum(1 for pat in _FINANCIAL_SIGNALS if re.search(pat, sample))
    return hits >= 2


def _score_item8_slice(slice_text: str) -> int:
    lower = slice_text.lower()
    score = 0
    for pat in _FINANCIAL_SIGNALS:
        if re.search(pat, lower[:_KEYWORD_WINDOW]):
            score += 2
    for pat in _FINANCIAL_HEADERS:
        if re.search(pat, lower):
            score += 3
    if re.search(r"\d{1,3}(?:,\d{3})+", lower):
        score += 2
    return score


def find_item8_bounds(text: str) -> tuple[int, int] | None:
    """Return (start, end) for Item 8 body, avoiding TOC false positives."""
    if not text.strip():
        return None

    item8_starts = _find_all_starts(text, _ITEM8_START_PATTERNS)
    if not item8_starts:
        return None

    item_end_starts = _find_all_starts(text, _ITEM_END_PATTERNS)
    candidates: list[tuple[int, int, int]] = []

    for s8 in item8_starts:
        ends_after = [e for e in item_end_starts if e > s8 + 100]
        e8 = ends_after[0] if ends_after else len(text)
        slice_text = text[s8:e8]
        score = _score_item8_slice(slice_text)
        if _has_financial_signals(slice_text):
            score += 10
        candidates.append((score, s8, e8))

    if not candidates:
        return None

    candidates.sort(key=lambda x: (-x[0], -x[1]))
    best_score, best_start, best_end = candidates[0]

    if best_score < 3 and len(candidates) > 1:
        last_before_end = max(candidates, key=lambda x: x[1])
        _, best_start, best_end = last_before_end

    return best_start, best_end


def _header_fallback_excerpt(text: str, max_chars: int) -> str:
    lower = text.lower()
    positions: list[int] = []
    for pat in _FINANCIAL_HEADERS:
        for m in re.finditer(pat, lower):
            positions.append(m.start())
    positions = sorted(set(positions))

    if not positions:
        return text[:max_chars]

    parts: list[str] = []
    total = 0
    half = _HEADER_WINDOW // 2
    for pos in positions:
        start = max(0, pos - half)
        block = text[start : start + _HEADER_WINDOW]
        if total + len(block) > max_chars:
            break
        parts.append(block)
        total += len(block) + 2

    return "\n\n".join(parts)[:max_chars]


def extract_item8_excerpt(text: str, max_chars: int = 100_000) -> Item8ExcerptResult:
    """Extract full Item 8 section for LLM (bounded by max_chars only)."""
    if not text.strip():
        return Item8ExcerptResult(
            text="",
            method="header_fallback",
            item8_start=None,
            item8_end=None,
            excerpt_chars=0,
            truncated=False,
        )

    bounds = find_item8_bounds(text)
    if bounds:
        start, end = bounds
        item8_body = text[start:end]
        excerpt = item8_body[:max_chars]
        return Item8ExcerptResult(
            text=excerpt,
            method="item_bounds",
            item8_start=start,
            item8_end=end,
            excerpt_chars=len(excerpt),
            truncated=len(item8_body) > max_chars,
        )

    excerpt = _header_fallback_excerpt(text, max_chars)
    return Item8ExcerptResult(
        text=excerpt,
        method="header_fallback",
        item8_start=None,
        item8_end=None,
        excerpt_chars=len(excerpt),
        truncated=False,
    )


def trim_to_financial_sections(text: str, max_chars: int = 100_000) -> str:
    """Deprecated alias; use extract_item8_excerpt."""
    return extract_item8_excerpt(text, max_chars).text
