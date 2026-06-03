from datetime import datetime

from app.schemas.actuals import ActualFinancialsDocument
from app.schemas.extraction import FiscalPeriod, MetricValue
from app.services.compare import (
    accuracy_summary,
    compare_period_to_actuals,
    count_fields_found,
    fields_found_percent,
    values_match,
)

USD = MetricValue(value=100.0, scale="thousands", confidence=0.9)
YEAR = MetricValue(value=2028.0, unit="YEAR", scale="ones", confidence=0.9)


def test_count_fields_found():
    period = FiscalPeriod(
        fiscal_year=2024,
        latest_debt_maturity=YEAR,
        best_segment_revenue=USD,
        non_us_total_assets=MetricValue(value=None, confidence=0.0),
    )
    assert count_fields_found(period) == 2
    assert fields_found_percent(period) == 67


def test_year_values_match_exactly():
    extracted = MetricValue(value=2028.0, unit="YEAR", scale="ones", confidence=0.9)
    assert values_match(extracted, 2028.0, "ones") is True
    assert values_match(extracted, 2027.0, "ones") is False


def test_accuracy_summary_excludes_missing():
    period = FiscalPeriod(
        fiscal_year=2024,
        latest_debt_maturity=YEAR,
        best_segment_revenue=USD,
        non_us_total_assets=MetricValue(value=None, confidence=0.0),
    )
    actuals = ActualFinancialsDocument(
        company_name="X",
        scale="thousands",
        fiscal_year=2024,
        latest_debt_maturity=2028.0,
        best_segment_revenue=50.0,
        non_us_total_assets=None,
        updated_at=datetime.utcnow(),
    )
    rows = compare_period_to_actuals(period, actuals)
    summary = accuracy_summary(rows)
    assert summary.compared == 2
    assert summary.matched == 1
    assert summary.percent == 50
