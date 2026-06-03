import json
import logging

from openai import OpenAI

from app.config import settings
from app.schemas.extraction import ExtractionResult

logger = logging.getLogger(__name__)
# 
# - latest_debt_maturity: calendar year of the latest/nearest significant contractual debt maturity from debt schedules or footnotes; unit must be "YEAR", scale "ones", value is the 4-digit year (e.g. 2028).
# - assets outside the United States may not be directly reported. It might be a breakdown by region or country. In that you'll have to sum it up.
SYSTEM_PROMPT = """You extract specific financial data points from a SEC Form 10-K filing document.
Search the full document, with emphasis on Item 8, debt footnotes, segment reporting, and geographic disclosures.
Return ONLY valid JSON matching the required schema.

Rules:
- Extract EVERY fiscal year column shown in relevant tables where applicable.
- Return one entry in "periods" per year column; do not collapse to only the most recent year.
- latest_debt_maturity: The maturity date could also be given as range of years. So you need to extract the latest year from the range.
- fiscal_year is required on each period (use the year label from the column header).
- best_segment_revenue: revenue of the single best-performing operating segment for that year; unit "USD" with appropriate scale from the filing.
- best_segment_revenue: This can be a breakdown table by different segments as well. So you'll need to find the one with the highest revenue and extract the value.
- non_us_total_assets: total assets outside the United States for that year; unit "USD" with appropriate scale.
- non_us_total_assets: This can also be found in the footnotes table where you'll find Total long-lived assets. It'll have a breakdown by region or country.
- non_us_total_assets and best_segment_revenue can be found in the same footnote. It can be called Segment Data, Segment or Segment Information and Geographic data etc. They are all in Item 8.
- If a metric is not found for a year column, set value to null and confidence to 0; keep the period if the year column exists.
- Parentheses mean negative numbers.
- For USD fields, set scale from footnotes: "in thousands" → thousands, "in millions" → millions, "in billions" → billions; else ones.
- value must be the raw number as printed (before multiplying by scale) for USD fields.
- source_snippet: short verbatim quote (max 200 chars) with the exact printed figure (commas, $, parentheses as in the filing).
- source_context: the full table row, footnote line, or 2–5 consecutive lines from the filing that contain that figure (verbatim; include column headers when helpful).
- confidence: 0.0–1.0 reflecting certainty.
"""

USER_PROMPT_TEMPLATE = """Extract these fields for each fiscal year column visible in the 10-K document below:
- latest_debt_maturity (calendar year, unit YEAR)
- best_segment_revenue (USD)
- non_us_total_assets (USD)

Return a "periods" array with one object per year column (newest year first if possible).

Company context: {company_name}{ticker_hint}

--- BEGIN DOCUMENT ---
{text}
--- END DOCUMENT ---
"""


class ExtractError(Exception):
    pass


def _usd_metric_schema() -> dict:
    return {
        "type": "object",
        "properties": {
            "value": {"type": ["number", "null"]},
            "unit": {"type": "string", "const": "USD"},
            "scale": {
                "type": "string",
                "enum": ["ones", "thousands", "millions", "billions"],
            },
            "source_snippet": {"type": ["string", "null"]},
            "source_context": {"type": ["string", "null"]},
            "confidence": {"type": "number"},
        },
        "required": [
            "value",
            "unit",
            "scale",
            "source_snippet",
            "source_context",
            "confidence",
        ],
        "additionalProperties": False,
    }


def _year_metric_schema() -> dict:
    return {
        "type": "object",
        "properties": {
            "value": {"type": ["number", "null"]},
            "unit": {"type": "string", "const": "YEAR"},
            "scale": {"type": "string", "const": "ones"},
            "source_snippet": {"type": ["string", "null"]},
            "source_context": {"type": ["string", "null"]},
            "confidence": {"type": "number"},
        },
        "required": [
            "value",
            "unit",
            "scale",
            "source_snippet",
            "source_context",
            "confidence",
        ],
        "additionalProperties": False,
    }


def _build_json_schema() -> dict:
    usd = _usd_metric_schema()
    year = _year_metric_schema()
    period_schema = {
        "type": "object",
        "properties": {
            "fiscal_year": {"type": "integer"},
            "latest_debt_maturity": year,
            "best_segment_revenue": usd,
            "non_us_total_assets": usd,
        },
        "required": [
            "fiscal_year",
            "latest_debt_maturity",
            "best_segment_revenue",
            "non_us_total_assets",
        ],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {
            "periods": {
                "type": "array",
                "items": period_schema,
                "minItems": 1,
            },
            "notes": {"type": ["string", "null"]},
        },
        "required": ["periods", "notes"],
        "additionalProperties": False,
    }


def extract_financials(
    text: str,
    company_name: str,
    ticker: str | None = None,
    *,
    api_key: str | None = None,
    model: str | None = None,
) -> ExtractionResult:
    key = api_key if api_key is not None else settings.openai_api_key
    if not key:
        raise ExtractError(
            "OPENAI_API_KEY is not set. Add it to backend/.env to run extraction."
        )

    client = OpenAI(api_key=key)
    model_name = model or settings.openai_model
    ticker_hint = f" (ticker: {ticker})" if ticker else ""

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": USER_PROMPT_TEMPLATE.format(
                    company_name=company_name,
                    ticker_hint=ticker_hint,
                    text=text,
                ),
            },
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "extraction_result",
                "strict": True,
                "schema": _build_json_schema(),
            },
        },
    )

    raw = response.choices[0].message.content
    if not raw:
        raise ExtractError("Empty response from LLM")

    try:
        data = json.loads(raw)
        return ExtractionResult.model_validate(data)
    except (json.JSONDecodeError, ValueError) as e:
        logger.exception("Failed to parse LLM response: %s", raw[:500])
        raise ExtractError(f"Invalid LLM response: {e}") from e
