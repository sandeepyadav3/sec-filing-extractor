from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.schemas.extraction import Scale


class ActualFinancialsInput(BaseModel):
    """Ground-truth values entered for verification."""

    company_name: str = Field(min_length=1)
    scale: Scale = "ones"
    fiscal_year: int = Field(ge=1900, le=2100)
    latest_debt_maturity: float | None = None
    best_segment_revenue: float | None = None
    non_us_total_assets: float | None = None


class ActualFinancialsDocument(ActualFinancialsInput):
    updated_at: datetime

    @model_validator(mode="before")
    @classmethod
    def coerce_legacy_null_fiscal_year(cls, data: object) -> object:
        if isinstance(data, dict) and data.get("fiscal_year") is None:
            return {**data, "fiscal_year": 0}
        return data
