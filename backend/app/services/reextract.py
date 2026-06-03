from pathlib import Path

from app.services.extraction_pipeline import (
    document_to_meta,
    run_document_ingest,
    run_llm_extraction,
)
from app.services.filing_repo import FilingRepository
from app.schemas.reextract import ReextractAllResponse, ReextractResultItem
from app.schemas.refinement import RefinementReextractStats
from app.services.extract import ExtractError
from app.services.ingest import IngestError
from app.services.refinement_repo import RefinementRepository
from app.services.refinement_snapshot import build_refinement_year_snapshots


async def perform_reextract(repo: FilingRepository, filing_id: str) -> None:
    """Re-ingest stored file and re-run LLM on full document text."""
    doc = await repo.get_raw_by_id(filing_id)
    if not doc:
        raise LookupError("Filing not found")

    oid = doc["_id"]
    file_path = doc.get("file_path")
    if not file_path or not Path(file_path).is_file():
        raise FileNotFoundError("Uploaded file no longer exists on disk")

    company_name = doc["company_name"]
    ticker = doc.get("ticker")
    mime_type = doc.get("mime_type")

    await repo.set_status(oid, "processing", error_message=None)

    document = run_document_ingest(Path(file_path), mime_type)
    financials = run_llm_extraction(document.text, company_name, ticker)

    await repo.set_status(
        oid,
        "done",
        financials=financials,
        extraction_meta=document_to_meta(document),
    )


async def perform_reextract_all(
    repo: FilingRepository,
    refinement_repo: RefinementRepository,
    description: str,
) -> ReextractAllResponse:
    """Re-extract every filing that is done/failed and still has its file on disk."""
    candidates = await repo.list_reextract_candidates()
    results: list[ReextractResultItem] = []

    for filing_id, company_name in candidates:
        try:
            await perform_reextract(repo, filing_id)
            results.append(
                ReextractResultItem(
                    filing_id=filing_id,
                    company_name=company_name,
                    status="success",
                )
            )
        except (IngestError, ExtractError) as e:
            await _mark_reextract_failed(repo, filing_id, str(e))
            results.append(
                ReextractResultItem(
                    filing_id=filing_id,
                    company_name=company_name,
                    status="failed",
                    error_message=str(e),
                )
            )
        except Exception as e:
            await _mark_reextract_failed(repo, filing_id, str(e))
            results.append(
                ReextractResultItem(
                    filing_id=filing_id,
                    company_name=company_name,
                    status="failed",
                    error_message=str(e),
                )
            )

    succeeded = sum(1 for r in results if r.status == "success")
    failed = len(results) - succeeded
    reextract_stats = RefinementReextractStats(
        total=len(results),
        succeeded=succeeded,
        failed=failed,
    )
    year_snapshots = await build_refinement_year_snapshots(repo)
    refinement = await refinement_repo.insert_run(
        description=description,
        reextract=reextract_stats,
        year_snapshots=year_snapshots,
    )
    return ReextractAllResponse(
        total=len(results),
        succeeded=succeeded,
        failed=failed,
        results=results,
        refinement_id=refinement.id,
    )


async def _mark_reextract_failed(
    repo: FilingRepository, filing_id: str, message: str
) -> None:
    doc = await repo.get_raw_by_id(filing_id)
    if doc:
        await repo.set_status(doc["_id"], "failed", error_message=message)
