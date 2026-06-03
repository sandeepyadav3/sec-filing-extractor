from app.schemas.refinement import RefinementYearSnapshot
from app.services.filing_repo import FilingRepository
from app.services.verification import (
    build_verification_for_year,
    years_with_saved_actuals,
)


async def build_refinement_year_snapshots(
    repo: FilingRepository,
) -> list[RefinementYearSnapshot]:
    filings = await repo.list_done_filings_with_financials()
    snapshots: list[RefinementYearSnapshot] = []
    for year in years_with_saved_actuals(filings):
        verification = build_verification_for_year(filings, year)
        summary = verification.summary
        snapshots.append(
            RefinementYearSnapshot(
                fiscal_year=year,
                portfolio_accuracy_percent=summary.portfolio_accuracy_percent,
                portfolio_matched=summary.portfolio_matched,
                portfolio_compared=summary.portfolio_compared,
                avg_fields_found_percent=summary.avg_fields_found_percent,
                companies_with_actuals=summary.companies_with_actuals,
                companies=summary.companies,
            )
        )
    return snapshots
