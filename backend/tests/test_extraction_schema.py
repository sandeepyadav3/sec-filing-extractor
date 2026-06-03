import pytest
from pydantic import ValidationError

from app.schemas.extraction import ExtractionResult, FiscalPeriod, MetricValue

USD = MetricValue(value=1.0, scale="thousands", confidence=0.9)
YEAR = MetricValue(value=2028.0, unit="YEAR", scale="ones", confidence=0.9)


def _period(year: int) -> FiscalPeriod:
    return FiscalPeriod(
        fiscal_year=year,
        latest_debt_maturity=YEAR,
        best_segment_revenue=USD,
        non_us_total_assets=USD,
    )


def test_periods_sorted_descending():
    result = ExtractionResult(periods=[_period(2022), _period(2024), _period(2023)])
    assert [p.fiscal_year for p in result.periods] == [2024, 2023, 2022]


def test_rejects_duplicate_fiscal_years():
    with pytest.raises(ValidationError, match="Duplicate fiscal_year"):
        ExtractionResult(periods=[_period(2024), _period(2024)])


def test_rejects_empty_periods():
    with pytest.raises(ValidationError):
        ExtractionResult(periods=[])
