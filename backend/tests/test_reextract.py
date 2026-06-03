from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bson import ObjectId

from app.services.extraction_pipeline import DocumentTextResult
from app.services.filing_repo import FilingRepository
from app.services.extract import ExtractError
from app.schemas.refinement import RefinementRun
from app.services.refinement_repo import RefinementRepository
from app.services.reextract import perform_reextract, perform_reextract_all

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.fixture
def mock_repo(tmp_path):
    return FilingRepository(AsyncMock(), tmp_path)


@pytest.fixture
def mock_refinement_repo():
    repo = RefinementRepository(AsyncMock())
    repo.insert_run = AsyncMock(
        return_value=RefinementRun(
            id="ref1",
            description="test",
            created_at=__import__("datetime").datetime.utcnow(),
            model="gpt-test",
            reextract={"total": 0, "succeeded": 0, "failed": 0},
            year_snapshots=[],
        )
    )
    return repo


@pytest.mark.asyncio
async def test_reextract_uses_full_document_text(mock_repo):
    filing_id = ObjectId()
    doc = {
        "_id": filing_id,
        "company_name": "Acme",
        "ticker": "ACME",
        "mime_type": "text/html",
        "file_path": str(FIXTURES / "sample_10k_excerpt.html"),
    }
    mock_repo.get_raw_by_id = AsyncMock(return_value=doc)
    mock_repo.set_status = AsyncMock()

    document = DocumentTextResult(
        text="full document text for llm",
        raw_doc_chars=500_000,
        excerpt_chars=28,
        truncated=True,
    )

    with patch(
        "app.services.reextract.run_document_ingest",
        return_value=document,
    ) as mock_ingest:
        with patch(
            "app.services.reextract.run_llm_extraction",
            return_value=MagicMock(),
        ) as mock_llm:
            await perform_reextract(mock_repo, str(filing_id))

    mock_ingest.assert_called_once()
    mock_llm.assert_called_once_with("full document text for llm", "Acme", "ACME")

    last_done = [
        c for c in mock_repo.set_status.call_args_list if c[0][1] == "done"
    ]
    assert last_done
    meta = last_done[-1].kwargs["extraction_meta"]
    assert meta.section == "full_document"
    assert meta.excerpt_chars == 28
    assert meta.truncated is True


@pytest.mark.asyncio
async def test_reextract_from_stored_file(mock_repo):
    html = FIXTURES / "sample_10k_excerpt.html"
    filing_id = ObjectId()
    doc = {
        "_id": filing_id,
        "company_name": "Acme",
        "ticker": None,
        "mime_type": "text/html",
        "file_path": str(html),
    }
    mock_repo.get_raw_by_id = AsyncMock(return_value=doc)
    mock_repo.set_status = AsyncMock()

    with patch(
        "app.services.reextract.run_llm_extraction",
        return_value=MagicMock(),
    ) as mock_llm:
        await perform_reextract(mock_repo, str(filing_id))

    mock_llm.assert_called_once()
    assert len(mock_llm.call_args[0][0]) > 100

    last_done = [
        c for c in mock_repo.set_status.call_args_list if c[0][1] == "done"
    ]
    assert last_done
    assert last_done[-1].kwargs["extraction_meta"].section == "full_document"


@pytest.mark.asyncio
async def test_reextract_all_collects_success_and_failure(mock_repo, mock_refinement_repo):
    id_ok = str(ObjectId())
    id_fail = str(ObjectId())
    mock_repo.list_reextract_candidates = AsyncMock(
        return_value=[(id_ok, "Alpha Co"), (id_fail, "Beta Co")]
    )
    mock_repo.get_raw_by_id = AsyncMock(return_value={"_id": ObjectId()})
    mock_repo.set_status = AsyncMock()

    async def fake_reextract(repo, filing_id):
        if filing_id == id_fail:
            raise ExtractError("LLM failed")

    with patch(
        "app.services.reextract.perform_reextract",
        side_effect=fake_reextract,
    ):
        with patch(
            "app.services.reextract.build_refinement_year_snapshots",
            return_value=[],
        ):
            result = await perform_reextract_all(
                mock_repo, mock_refinement_repo, "prompt tweak v1"
            )

    assert result.total == 2
    assert result.succeeded == 1
    assert result.failed == 1
    assert result.refinement_id == "ref1"
    by_id = {r.filing_id: r for r in result.results}
    assert by_id[id_ok].status == "success"
    assert by_id[id_fail].status == "failed"
    assert by_id[id_fail].error_message == "LLM failed"
    mock_refinement_repo.insert_run.assert_awaited_once()
