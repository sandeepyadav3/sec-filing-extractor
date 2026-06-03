import json
from unittest.mock import MagicMock, patch

import pytest

from app.schemas.extraction import ExtractionResult
from app.services.extract import ExtractError, extract_financials
from tests.conftest import USD_METRIC, period_dict

MOCK_PAYLOAD = {
    "periods": [
        period_dict(2024, usd_value=1250.0),
        period_dict(2023, usd_value=1100.0),
    ],
    "notes": None,
}


def test_extract_financials_parses_mocked_llm():
    mock_message = MagicMock()
    mock_message.content = json.dumps(MOCK_PAYLOAD)
    mock_choice = MagicMock()
    mock_choice.message = mock_message
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]

    with patch("app.services.extract.OpenAI") as mock_openai_cls:
        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client
        mock_client.chat.completions.create.return_value = mock_response

        result = extract_financials(
            "sample text",
            "Acme Corp",
            ticker="ACME",
            api_key="test-key",
        )

    assert isinstance(result, ExtractionResult)
    assert len(result.periods) == 2
    assert result.periods[0].fiscal_year == 2024
    assert result.periods[1].fiscal_year == 2023
    assert result.periods[0].best_segment_revenue.value == 1250.0
    assert result.periods[0].latest_debt_maturity.unit == "YEAR"


def test_extract_requires_api_key():
    with pytest.raises(ExtractError, match="OPENAI_API_KEY"):
        extract_financials("text", "Acme", api_key="")
