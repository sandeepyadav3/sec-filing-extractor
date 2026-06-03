from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request

from app.services.filing_repo import FilingRepository

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _get_repo(request: Request) -> FilingRepository:
    uploads = Path(__file__).resolve().parents[2] / "storage" / "uploads"
    return FilingRepository(request.app.state.database, uploads)


@router.get("")
async def get_dashboard(
    request: Request,
    fiscal_year: int | None = Query(None, ge=1900, le=2100),
):
    repo = _get_repo(request)
    result = await repo.build_dashboard(fiscal_year)
    if fiscal_year is not None and result.available_years and fiscal_year not in result.available_years:
        raise HTTPException(
            status_code=404,
            detail=f"No extracted data for fiscal year {fiscal_year}",
        )
    return result
