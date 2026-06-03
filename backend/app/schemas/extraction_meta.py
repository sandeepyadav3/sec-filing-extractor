from typing import Literal

from pydantic import BaseModel

ExtractionSection = Literal["full_document", "item8"]


class ExtractionMeta(BaseModel):
    section: ExtractionSection = "full_document"
    excerpt_chars: int = 0
    truncated: bool = False
    # Legacy fields from Item 8 slicing (older filings)
    item8_start: int | None = None
    item8_end: int | None = None
    method: Literal["item_bounds", "header_fallback"] | None = None
