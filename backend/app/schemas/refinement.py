from datetime import datetime

from pydantic import BaseModel, Field


class ReextractAllRequest(BaseModel):
    description: str = Field(min_length=1, max_length=500)


class RefinementReextractStats(BaseModel):
    total: int
    succeeded: int
    failed: int


class RefinementYearSnapshot(BaseModel):
    fiscal_year: int
    portfolio_accuracy_percent: int | None = None
    portfolio_matched: int = 0
    portfolio_compared: int = 0
    avg_fields_found_percent: int | None = None
    companies_with_actuals: int = 0
    companies: int = 0


class RefinementRun(BaseModel):
    id: str
    description: str
    created_at: datetime
    model: str
    reextract: RefinementReextractStats
    year_snapshots: list[RefinementYearSnapshot] = []


class RefinementRunListResponse(BaseModel):
    runs: list[RefinementRun] = []
