"""Shared fixtures for extraction field tests."""

USD_METRIC = {
    "value": 100.0,
    "unit": "USD",
    "scale": "thousands",
    "source_snippet": "x",
    "source_context": None,
    "confidence": 0.9,
}

YEAR_METRIC = {
    "value": 2028.0,
    "unit": "YEAR",
    "scale": "ones",
    "source_snippet": "maturity 2028",
    "source_context": None,
    "confidence": 0.9,
}


def period_dict(
    year: int,
    *,
    usd_value: float = 100.0,
    year_value: float = 2028.0,
) -> dict:
    usd = {**USD_METRIC, "value": usd_value}
    return {
        "fiscal_year": year,
        "latest_debt_maturity": {**YEAR_METRIC, "value": year_value},
        "best_segment_revenue": usd,
        "non_us_total_assets": usd,
    }
