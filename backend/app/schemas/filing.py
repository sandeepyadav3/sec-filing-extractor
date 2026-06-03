from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.actuals import ActualFinancialsDocument
from app.schemas.extraction import FinancialsDocument
from app.schemas.extraction_meta import ExtractionMeta

FilingStatus = Literal["pending", "processing", "done", "failed"]


class FilingListItem(BaseModel):
    id: str
    company_name: str
    ticker: str | None
    original_filename: str
    status: FilingStatus
    error_message: str | None
    created_at: datetime
    has_financials: bool
    has_actuals: bool


class FilingDetail(BaseModel):
    id: str
    company_name: str
    ticker: str | None
    original_filename: str
    mime_type: str
    status: FilingStatus
    error_message: str | None
    created_at: datetime
    financials: FinancialsDocument | None = None
    actuals: ActualFinancialsDocument | None = None
    extraction_meta: ExtractionMeta | None = None
    insights: list[dict] = Field(default_factory=list)
