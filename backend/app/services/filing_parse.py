from typing import Any

from app.schemas.actuals import ActualFinancialsDocument
from app.schemas.extraction import FinancialsDocument, FiscalPeriod
from app.schemas.extraction_meta import ExtractionMeta


def parse_financials(raw: dict[str, Any] | None) -> FinancialsDocument | None:
    if not raw:
        return None
    return FinancialsDocument.model_validate(raw)


def parse_actuals(raw: dict[str, Any] | None) -> ActualFinancialsDocument | None:
    if not raw:
        return None
    return ActualFinancialsDocument.model_validate(raw)


def parse_extraction_meta(raw: dict[str, Any] | None) -> ExtractionMeta | None:
    if not raw:
        return None
    return ExtractionMeta.model_validate(raw)


def period_for_year(
    periods: list[FiscalPeriod], fiscal_year: int
) -> FiscalPeriod | None:
    for period in periods:
        if period.fiscal_year == fiscal_year:
            return period
    return None
