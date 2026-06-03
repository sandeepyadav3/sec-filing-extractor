from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from app.main import app
from app.services.filing_repo import FilingRepository
from app.services.refinement_repo import RefinementRepository
from app.services.refinement_snapshot import build_refinement_year_snapshots
from tests.conftest import period_dict


def _financials(periods: list[dict]) -> dict:
    return {
        "periods": periods,
        "notes": None,
        "model": "test",
        "extracted_at": datetime.utcnow().isoformat(),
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


@pytest.fixture
def repo(tmp_path):
    return FilingRepository(AsyncMock(), tmp_path)


@pytest.mark.asyncio
async def test_refinement_snapshot_multi_year(repo):
    docs = [
        {
            "_id": ObjectId(),
            "company_name": "A",
            "status": "done",
            "financials": _financials([period_dict(2024, usd_value=1000)]),
            "actuals": {
                "company_name": "A",
                "scale": "thousands",
                "fiscal_year": 2024,
                "latest_debt_maturity": 2028.0,
                "best_segment_revenue": 1000.0,
                "non_us_total_assets": None,
                "updated_at": datetime.utcnow().isoformat(),
            },
        },
        {
            "_id": ObjectId(),
            "company_name": "B",
            "status": "done",
            "financials": _financials([period_dict(2023, usd_value=500)]),
            "actuals": {
                "company_name": "B",
                "scale": "thousands",
                "fiscal_year": 2023,
                "latest_debt_maturity": 2027.0,
                "best_segment_revenue": 500.0,
                "non_us_total_assets": None,
                "updated_at": datetime.utcnow().isoformat(),
            },
        },
    ]
    repo._col.find = lambda _filter: _cursor(docs)

    snapshots = await build_refinement_year_snapshots(repo)

    years = {s.fiscal_year for s in snapshots}
    assert years == {2024, 2023}
    by_year = {s.fiscal_year: s for s in snapshots}
    assert by_year[2024].portfolio_accuracy_percent == 100
    assert by_year[2023].companies_with_actuals == 1


@pytest.mark.asyncio
async def test_list_refinements_ordered():
    db = AsyncMock()
    older = ObjectId()
    newer = ObjectId()
    docs = [
        {
            "_id": newer,
            "description": "newer",
            "created_at": datetime(2024, 6, 2),
            "model": "m",
            "reextract": {"total": 1, "succeeded": 1, "failed": 0},
            "year_snapshots": [],
        },
        {
            "_id": older,
            "description": "older",
            "created_at": datetime(2024, 6, 1),
            "model": "m",
            "reextract": {"total": 1, "succeeded": 1, "failed": 0},
            "year_snapshots": [],
        },
    ]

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

        def sort(self, *_args, **_kwargs):
            return self

        def limit(self, *_args, **_kwargs):
            return self

    col = MagicMock()
    col.find.return_value = Cursor(docs)
    db.__getitem__ = MagicMock(return_value=col)

    refinement_repo = RefinementRepository(db)
    runs = await refinement_repo.list_runs()

    assert len(runs) == 2
    assert runs[0].description == "newer"
    assert runs[1].description == "older"


def test_reextract_all_requires_description():
    client = TestClient(app)
    response = client.post("/api/filings/re-extract-all", json={})
    assert response.status_code == 422
