from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response

from app.config import settings
from app.schemas.actuals import ActualFinancialsInput
from app.services.extract import ExtractError
from app.services.extraction_pipeline import (
    document_to_meta,
    run_document_ingest,
    run_llm_extraction,
)
from app.services.filing_repo import FilingRepository
from app.services.ingest import IngestError
from app.schemas.refinement import ReextractAllRequest
from app.services.refinement_repo import RefinementRepository
from app.services.filing_parse import period_for_year
from app.services.reextract import perform_reextract, perform_reextract_all
from app.services.source_preview import (
    build_source_preview,
    render_pdf_region,
    validate_field_key,
)

router = APIRouter(prefix="/api/filings", tags=["filings"])

ALLOWED_SUFFIXES = {".pdf", ".html", ".htm"}


def _get_repo(request: Request) -> FilingRepository:
    uploads = Path(__file__).resolve().parents[2] / "storage" / "uploads"
    return FilingRepository(request.app.state.database, uploads)


def _get_refinement_repo(request: Request) -> RefinementRepository:
    return RefinementRepository(request.app.state.database)


@router.post("", status_code=201)
async def create_filing(
    request: Request,
    company_name: str = Form(...),
    file: UploadFile = File(...),
    ticker: str | None = Form(None),
):
    if not company_name.strip():
        raise HTTPException(status_code=400, detail="company_name is required")

    filename = file.filename or "upload"
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(
            status_code=400,
            detail="Only .pdf, .html, and .htm files are supported",
        )

    content = await file.read()
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds {settings.max_upload_mb} MB limit",
        )
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")

    repo = _get_repo(request)
    saved_path = repo.save_upload(filename, content)
    filing_id = await repo.create_pending(
        company_name=company_name.strip(),
        ticker=ticker.strip() if ticker else None,
        original_filename=filename,
        mime_type=file.content_type or "application/octet-stream",
        file_path=str(saved_path),
    )

    try:
        document = run_document_ingest(saved_path, file.content_type)
        extraction_meta = document_to_meta(document)
        financials = run_llm_extraction(
            document.text,
            company_name.strip(),
            ticker.strip() if ticker else None,
        )
        await repo.set_status(
            filing_id,
            "done",
            financials=financials,
            extraction_meta=extraction_meta,
        )
    except IngestError as e:
        await repo.set_status(filing_id, "failed", error_message=str(e))
        raise HTTPException(status_code=422, detail=str(e)) from e
    except ExtractError as e:
        await repo.set_status(filing_id, "failed", error_message=str(e))
        raise HTTPException(status_code=502, detail=str(e)) from e
    except Exception as e:
        await repo.set_status(filing_id, "failed", error_message=str(e))
        raise HTTPException(status_code=500, detail="Extraction failed") from e

    detail = await repo.get_by_id(str(filing_id))
    if not detail:
        raise HTTPException(status_code=500, detail="Filing not found after save")
    return detail


@router.post("/re-extract-all")
async def re_extract_all_filings(request: Request, body: ReextractAllRequest):
    repo = _get_repo(request)
    refinement_repo = _get_refinement_repo(request)
    return await perform_reextract_all(repo, refinement_repo, body.description)


@router.post("/{filing_id}/re-extract")
async def re_extract_filing(filing_id: str, request: Request):
    repo = _get_repo(request)
    try:
        await perform_reextract(repo, filing_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid filing id") from None
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except IngestError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    except ExtractError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e
    except Exception as e:
        doc = await repo.get_raw_by_id(filing_id)
        if doc:
            await repo.set_status(doc["_id"], "failed", error_message=str(e))
        raise HTTPException(status_code=500, detail="Re-extraction failed") from e

    detail = await repo.get_by_id(filing_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Filing not found")
    return detail


@router.get("")
async def list_filings(request: Request):
    repo = _get_repo(request)
    return await repo.list_filings()


@router.get("/{filing_id}/source-preview")
async def get_source_preview(
    filing_id: str,
    request: Request,
    fiscal_year: int = Query(..., ge=1900, le=2100),
    field: str = Query(...),
):
    try:
        validate_field_key(field)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    repo = _get_repo(request)
    try:
        doc = await repo.get_raw_by_id(filing_id)
        detail = await repo.get_by_id(filing_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid filing id") from None
    if not doc or not detail or not detail.financials:
        raise HTTPException(status_code=404, detail="Filing or financials not found")

    period = period_for_year(detail.financials.periods, fiscal_year)
    if period is None:
        raise HTTPException(status_code=404, detail="Fiscal year not found for filing")

    metric = getattr(period, field)
    file_path = doc.get("file_path")
    if not file_path or not Path(file_path).is_file():
        raise HTTPException(status_code=404, detail="Source file not found on disk")

    return build_source_preview(
        Path(file_path),
        doc.get("mime_type"),
        metric,
    )


@router.get("/{filing_id}/source-preview/image")
async def get_source_preview_image(
    filing_id: str,
    request: Request,
    fiscal_year: int = Query(..., ge=1900, le=2100),
    field: str = Query(...),
):
    try:
        validate_field_key(field)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    repo = _get_repo(request)
    try:
        doc = await repo.get_raw_by_id(filing_id)
        detail = await repo.get_by_id(filing_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid filing id") from None
    if not doc or not detail or not detail.financials:
        raise HTTPException(status_code=404, detail="Filing or financials not found")

    period = period_for_year(detail.financials.periods, fiscal_year)
    if period is None:
        raise HTTPException(status_code=404, detail="Fiscal year not found for filing")

    metric = getattr(period, field)
    quote = (metric.source_context or metric.source_snippet or "").strip()
    if not quote:
        raise HTTPException(status_code=404, detail="No source quote for this metric")

    file_path = Path(doc.get("file_path", ""))
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="Source file not found on disk")

    suffix = file_path.suffix.lower()
    mime = doc.get("mime_type")
    is_pdf = suffix == ".pdf" or (mime and "pdf" in mime)
    if not is_pdf:
        raise HTTPException(status_code=404, detail="Source preview image is only for PDF filings")

    png = render_pdf_region(file_path, quote)
    if not png:
        raise HTTPException(status_code=404, detail="Could not locate text in PDF")

    return Response(content=png, media_type="image/png")


@router.get("/{filing_id}")
async def get_filing(filing_id: str, request: Request):
    repo = _get_repo(request)
    try:
        detail = await repo.get_by_id(filing_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid filing id") from None
    if not detail:
        raise HTTPException(status_code=404, detail="Filing not found")
    return detail


@router.put("/{filing_id}/actuals")
async def save_actuals(
    filing_id: str,
    payload: ActualFinancialsInput,
    request: Request,
):
    repo = _get_repo(request)
    try:
        detail = await repo.set_actuals(filing_id, payload)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid filing id") from None
    if not detail:
        raise HTTPException(status_code=404, detail="Filing not found")
    return detail


@router.delete("/{filing_id}", status_code=204)
async def delete_filing(filing_id: str, request: Request):
    repo = _get_repo(request)
    try:
        deleted = await repo.delete(filing_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid filing id") from None
    if not deleted:
        raise HTTPException(status_code=404, detail="Filing not found")
