from pydantic import BaseModel


class DashboardCompanyRow(BaseModel):
    filing_id: str
    company_name: str
    ticker: str | None = None
    latest_debt_maturity: float | None = None
    best_segment_revenue: float | None = None
    non_us_total_assets: float | None = None


class DashboardVerificationRow(BaseModel):
    filing_id: str
    company_name: str
    ticker: str | None = None
    fields_found: int
    fields_found_percent: int
    has_actuals_for_year: bool
    accuracy_percent: int | None = None
    matched: int | None = None
    compared: int | None = None


class DashboardVerificationSummary(BaseModel):
    companies: int
    companies_with_actuals: int
    companies_with_actuals_other_year: int = 0
    avg_fields_found_percent: int | None
    portfolio_accuracy_percent: int | None
    portfolio_matched: int
    portfolio_compared: int


class DashboardVerification(BaseModel):
    summary: DashboardVerificationSummary
    companies: list[DashboardVerificationRow]


class DashboardResponse(BaseModel):
    fiscal_year: int | None = None
    available_years: list[int] = []
    companies: list[DashboardCompanyRow] = []
    verification: DashboardVerification | None = None
