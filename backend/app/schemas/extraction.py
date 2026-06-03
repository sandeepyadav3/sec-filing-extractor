from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.config import settings

Scale = Literal["ones", "thousands", "millions", "billions"]
MetricUnit = Literal["USD", "YEAR"]

METRIC_KEYS = (
    "latest_debt_maturity",
    "best_segment_revenue",
    "non_us_total_assets",
)

FIELD_KEYS = METRIC_KEYS

YEAR_METRIC_KEYS = frozenset({"latest_debt_maturity"})


class MetricValue(BaseModel):
    value: float | None = None
    unit: MetricUnit = "USD"
    scale: Scale = "ones"
    source_snippet: str | None = Field(default=None, max_length=500)
    source_context: str | None = Field(
        default=None,
        max_length=1200,
        description="Verbatim lines or table row from the filing containing the figure",
    )
    confidence: float = Field(ge=0.0, le=1.0, default=0.0)


FieldValue = MetricValue


class FiscalPeriod(BaseModel):
    fiscal_year: int
    latest_debt_maturity: MetricValue
    best_segment_revenue: MetricValue
    non_us_total_assets: MetricValue


class ExtractionResult(BaseModel):
    periods: list[FiscalPeriod] = Field(min_length=1)
    notes: str | None = None

    @field_validator("periods")
    @classmethod
    def validate_periods(cls, periods: list[FiscalPeriod]) -> list[FiscalPeriod]:
        if len(periods) > settings.max_periods:
            raise ValueError(
                f"At most {settings.max_periods} fiscal periods allowed, got {len(periods)}"
            )
        years = [p.fiscal_year for p in periods]
        if len(years) != len(set(years)):
            raise ValueError("Duplicate fiscal_year values in periods")
        return sorted(periods, key=lambda p: p.fiscal_year, reverse=True)


class FinancialsDocument(BaseModel):
    """Stored on filing document after LLM extraction."""

    periods: list[FiscalPeriod] = Field(min_length=1)
    notes: str | None = None
    model: str
    extracted_at: datetime

    @classmethod
    def from_extraction(cls, result: ExtractionResult, model: str) -> "FinancialsDocument":
        return cls(
            periods=result.periods,
            notes=result.notes,
            model=model,
            extracted_at=datetime.utcnow(),
        )
