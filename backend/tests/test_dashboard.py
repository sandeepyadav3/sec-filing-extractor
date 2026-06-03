from datetime import datetime
from unittest.mock import AsyncMock

import pytest
from bson import ObjectId

from app.services.filing_repo import FilingRepository
from tests.conftest import period_dict

USD_METRIC = {
    "value": 100.0,
    "unit": "USD",
    "scale": "thousands",
    "source_snippet": "x",
    "confidence": 0.9,
}


def _financials(periods: list[dict]) -> dict:
    return {
        "periods": periods,
        "notes": None,
        "model": "test",
        "extracted_at": datetime.utcnow().isoformat(),
    }


def _period(year: int, usd_value: float) -> dict:
    return period_dict(year, usd_value=usd_value)


def _period_partial(year: int) -> dict:
    """2 of 3 fields have values."""
    from tests.conftest import YEAR_METRIC

    return {
        "fiscal_year": year,
        "latest_debt_maturity": {**YEAR_METRIC, "value": None},
        "best_segment_revenue": {**USD_METRIC, "value": 100.0},
        "non_us_total_assets": {**USD_METRIC, "value": 200.0},
    }


def _cursor(docs):
    class Cursor:
        def __init__(self, items):
            self._docs = iter(items)

        def __aiter__(self):
            return self

        async def __anext__(self):
            try:
                return next(self._docs)
            except StopIteration:
                raise StopAsyncIteration from None

    return Cursor(docs)


def _find_done(docs: list[dict]):
    """Mock find that returns only status=done filings, like the real query."""
    return lambda _filter: _cursor([d for d in docs if d.get("status") == "done"])


@pytest.fixture
def repo(tmp_path):
    return FilingRepository(AsyncMock(), tmp_path)


@pytest.mark.asyncio
async def test_build_dashboard_filters_by_fiscal_year(repo):
    id_a = ObjectId()
    id_b = ObjectId()
    docs = [
        {
            "_id": id_a,
            "company_name": "Acme",
            "ticker": "ACME",
            "status": "done",
            "financials": _financials([_period(2024, 1000), _period(2023, 900)]),
        },
        {
            "_id": id_b,
            "company_name": "Beta",
            "ticker": None,
            "status": "done",
            "financials": _financials([_period(2024, 2000)]),
        },
        {
            "_id": ObjectId(),
            "company_name": "Pending",
            "status": "processing",
            "financials": None,
        },
    ]

    repo._col.find = _find_done(docs)

    result = await repo.build_dashboard(2024)

    assert result.fiscal_year == 2024
    assert result.available_years == [2024, 2023]
    assert len(result.companies) == 2
    by_name = {c.company_name: c for c in result.companies}
    assert by_name["Acme"].best_segment_revenue == 1_000_000
    assert by_name["Beta"].best_segment_revenue == 2_000_000


@pytest.mark.asyncio
async def test_build_dashboard_defaults_to_latest_year(repo):
    doc = {
        "_id": ObjectId(),
        "company_name": "Acme",
        "ticker": None,
        "status": "done",
        "financials": _financials([_period(2023, 500), _period(2024, 600)]),
    }

    repo._col.find = lambda _filter: _cursor([doc])

    result = await repo.build_dashboard(None)

    assert result.fiscal_year == 2024
    assert result.companies[0].best_segment_revenue == 600_000


@pytest.mark.asyncio
async def test_build_dashboard_empty_when_no_done_filings(repo):
    class Cursor:
        def __aiter__(self):
            return self

        async def __anext__(self):
            raise StopAsyncIteration

    repo._col.find = lambda _filter: Cursor()

    result = await repo.build_dashboard(None)

    assert result.available_years == []
    assert result.companies == []
    assert result.verification is not None
    assert result.verification.summary.companies == 0


@pytest.mark.asyncio
async def test_build_dashboard_includes_company_without_period_for_year(repo):
    doc = {
        "_id": ObjectId(),
        "company_name": "Gamma",
        "ticker": None,
        "status": "done",
        "financials": _financials([_period(2023, 100)]),
    }
    repo._col.find = lambda _filter: _cursor([doc])

    result = await repo.build_dashboard(2024)

    assert len(result.companies) == 1
    assert result.companies[0].company_name == "Gamma"
    assert result.companies[0].best_segment_revenue is None
    assert result.verification is not None
    assert result.verification.companies[0].fields_found == 0


@pytest.mark.asyncio
async def test_build_dashboard_includes_done_without_financials(repo):
    doc = {
        "_id": ObjectId(),
        "company_name": "No Extract",
        "ticker": None,
        "status": "done",
        "financials": None,
    }
    repo._col.find = lambda _filter: _cursor([doc])

    result = await repo.build_dashboard(None)

    assert len(result.companies) == 1
    assert result.companies[0].company_name == "No Extract"
    assert result.verification.companies[0].fields_found == 0


@pytest.mark.asyncio
async def test_verification_fields_found_percent(repo):
    doc = {
        "_id": ObjectId(),
        "company_name": "Partial",
        "ticker": None,
        "status": "done",
        "financials": _financials([_period_partial(2024)]),
    }
    repo._col.find = lambda _filter: _cursor([doc])

    result = await repo.build_dashboard(2024)

    assert result.verification is not None
    row = result.verification.companies[0]
    assert row.fields_found == 2
    assert row.fields_found_percent == 67
    assert result.verification.summary.avg_fields_found_percent == 67


@pytest.mark.asyncio
async def test_verification_accuracy_when_actuals_match(repo):
    doc = {
        "_id": ObjectId(),
        "company_name": "Verified",
        "ticker": None,
        "status": "done",
            "financials": _financials([
                period_dict(2024, usd_value=1000, year_value=2028)
            ]),
            "actuals": {
                "company_name": "Verified",
                "scale": "thousands",
                "fiscal_year": 2024,
                "latest_debt_maturity": 2028.0,
                "best_segment_revenue": 1000.0,
                "non_us_total_assets": 1000.0,
            "updated_at": datetime.utcnow().isoformat(),
        },
    }
    repo._col.find = lambda _filter: _cursor([doc])

    result = await repo.build_dashboard(2024)

    row = result.verification.companies[0]
    assert row.has_actuals_for_year is True
    assert row.accuracy_percent == 100
    assert row.matched == 3
    assert row.compared == 3


@pytest.mark.asyncio
async def test_verification_skips_accuracy_when_actuals_wrong_year(repo):
    doc = {
        "_id": ObjectId(),
        "company_name": "Mismatch Year",
        "ticker": None,
        "status": "done",
        "financials": _financials([_period(2024, 500)]),
        "actuals": {
            "company_name": "Mismatch Year",
            "scale": "thousands",
            "fiscal_year": 2023,
            "latest_debt_maturity": 2027.0,
            "best_segment_revenue": 500.0,
            "non_us_total_assets": None,
            "updated_at": datetime.utcnow().isoformat(),
        },
    }
    repo._col.find = lambda _filter: _cursor([doc])

    result = await repo.build_dashboard(2024)

    row = result.verification.companies[0]
    assert row.has_actuals_for_year is False
    assert row.accuracy_percent is None
    assert result.verification.summary.companies_with_actuals == 0


@pytest.mark.asyncio
async def test_verification_portfolio_accuracy_pooled(repo):
    id_a = ObjectId()
    id_b = ObjectId()
    docs = [
        {
            "_id": id_a,
            "company_name": "A",
            "ticker": None,
            "status": "done",
            "financials": _financials([_period(2024, 100)]),
            "actuals": {
                "company_name": "A",
                "scale": "thousands",
                "fiscal_year": 2024,
                "latest_debt_maturity": 2028.0,
                "best_segment_revenue": 100.0,
                "non_us_total_assets": None,
                "updated_at": datetime.utcnow().isoformat(),
            },
        },
        {
            "_id": id_b,
            "company_name": "B",
            "ticker": None,
            "status": "done",
            "financials": _financials([_period(2024, 200)]),
            "actuals": {
                "company_name": "B",
                "scale": "thousands",
                "fiscal_year": 2024,
                "latest_debt_maturity": 2027.0,
                "best_segment_revenue": 999.0,
                "non_us_total_assets": None,
                "updated_at": datetime.utcnow().isoformat(),
            },
        },
    ]
    repo._col.find = lambda _filter: _cursor(docs)

    result = await repo.build_dashboard(2024)

    summary = result.verification.summary
    assert summary.companies_with_actuals == 2
    assert summary.portfolio_matched == 2
    assert summary.portfolio_compared == 4
    assert summary.portfolio_accuracy_percent == 50  # 2 matches of 4 compared fields
