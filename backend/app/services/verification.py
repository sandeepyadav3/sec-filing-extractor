from typing import Any

from app.schemas.dashboard import (
    DashboardVerification,
    DashboardVerificationRow,
    DashboardVerificationSummary,
)
from app.schemas.extraction import FinancialsDocument
from app.services.compare import (
    accuracy_summary,
    compare_period_to_actuals,
    count_fields_found,
    fields_found_percent,
)
from app.services.filing_parse import parse_actuals, period_for_year


def build_verification_for_year(
    filings: list[tuple[dict[str, Any], FinancialsDocument | None]],
    fiscal_year: int | None,
) -> DashboardVerification:
    verification_rows: list[DashboardVerificationRow] = []
    portfolio_matched = 0
    portfolio_compared = 0
    companies_with_actuals = 0
    companies_with_actuals_other_year = 0

    for doc, financials in filings:
        period = (
            period_for_year(financials.periods, fiscal_year)
            if financials is not None and fiscal_year is not None
            else None
        )
        filing_id = str(doc["_id"])
        found = count_fields_found(period) if period is not None else 0
        ff_percent = fields_found_percent(period) if period is not None else 0
        actuals = parse_actuals(doc.get("actuals"))
        has_actuals_for_year = (
            fiscal_year is not None
            and actuals is not None
            and actuals.fiscal_year == fiscal_year
        )
        accuracy_percent: int | None = None
        matched: int | None = None
        compared: int | None = None
        if has_actuals_for_year and actuals is not None and period is not None:
            summary = accuracy_summary(compare_period_to_actuals(period, actuals))
            accuracy_percent = summary.percent
            matched = summary.matched
            compared = summary.compared
            portfolio_matched += summary.matched
            portfolio_compared += summary.compared
            companies_with_actuals += 1

        if (
            fiscal_year is not None
            and actuals is not None
            and actuals.fiscal_year != fiscal_year
        ):
            companies_with_actuals_other_year += 1

        verification_rows.append(
            DashboardVerificationRow(
                filing_id=filing_id,
                company_name=doc["company_name"],
                ticker=doc.get("ticker"),
                fields_found=found,
                fields_found_percent=ff_percent,
                has_actuals_for_year=has_actuals_for_year,
                accuracy_percent=accuracy_percent,
                matched=matched,
                compared=compared,
            )
        )

    verification_rows.sort(key=lambda r: r.company_name.lower())
    n = len(verification_rows)
    avg_ff = (
        round(sum(r.fields_found_percent for r in verification_rows) / n)
        if n
        else None
    )
    portfolio_accuracy = (
        round(portfolio_matched / portfolio_compared * 100)
        if portfolio_compared
        else None
    )
    return DashboardVerification(
        summary=DashboardVerificationSummary(
            companies=n,
            companies_with_actuals=companies_with_actuals,
            companies_with_actuals_other_year=companies_with_actuals_other_year,
            avg_fields_found_percent=avg_ff,
            portfolio_accuracy_percent=portfolio_accuracy,
            portfolio_matched=portfolio_matched,
            portfolio_compared=portfolio_compared,
        ),
        companies=verification_rows,
    )


def years_with_saved_actuals(
    filings: list[tuple[dict[str, Any], FinancialsDocument]],
) -> list[int]:
    years: set[int] = set()
    for doc, _financials in filings:
        actuals = parse_actuals(doc.get("actuals"))
        if actuals is not None and actuals.fiscal_year:
            years.add(actuals.fiscal_year)
    return sorted(years, reverse=True)
