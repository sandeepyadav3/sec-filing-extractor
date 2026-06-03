from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db.collections import FILINGS
from app.schemas.actuals import ActualFinancialsDocument, ActualFinancialsInput
from app.schemas.extraction import FinancialsDocument
from app.schemas.extraction_meta import ExtractionMeta
from app.schemas.dashboard import DashboardCompanyRow, DashboardResponse
from app.schemas.filing import FilingDetail, FilingListItem, FilingStatus
from app.services.compare import metric_absolute
from app.services.filing_parse import (
    parse_actuals,
    parse_extraction_meta,
    parse_financials,
    period_for_year,
)
from app.services.verification import build_verification_for_year


def _oid(id_str: str) -> ObjectId:
    try:
        return ObjectId(id_str)
    except Exception as e:
        raise ValueError("Invalid filing id") from e


def _doc_to_list_item(doc: dict[str, Any]) -> FilingListItem:
    return FilingListItem(
        id=str(doc["_id"]),
        company_name=doc["company_name"],
        ticker=doc.get("ticker"),
        original_filename=doc["original_filename"],
        status=doc["status"],
        error_message=doc.get("error_message"),
        created_at=doc["created_at"],
        has_financials=doc.get("financials") is not None,
        has_actuals=doc.get("actuals") is not None,
    )


def _doc_to_detail(doc: dict[str, Any]) -> FilingDetail:
    return FilingDetail(
        id=str(doc["_id"]),
        company_name=doc["company_name"],
        ticker=doc.get("ticker"),
        original_filename=doc["original_filename"],
        mime_type=doc["mime_type"],
        status=doc["status"],
        error_message=doc.get("error_message"),
        created_at=doc["created_at"],
        financials=parse_financials(doc.get("financials")),
        actuals=parse_actuals(doc.get("actuals")),
        extraction_meta=parse_extraction_meta(doc.get("extraction_meta")),
        insights=doc.get("insights") or [],
    )


class FilingRepository:
    def __init__(self, db: AsyncIOMotorDatabase, uploads_dir: Path):
        self._col = db[FILINGS]
        self._uploads_dir = uploads_dir
        self._uploads_dir.mkdir(parents=True, exist_ok=True)

    def save_upload(self, filename: str, content: bytes) -> Path:
        safe_name = Path(filename).name
        unique = f"{uuid4().hex}_{safe_name}"
        path = self._uploads_dir / unique
        path.write_bytes(content)
        return path

    async def create_pending(
        self,
        *,
        company_name: str,
        ticker: str | None,
        original_filename: str,
        mime_type: str,
        file_path: str,
    ) -> ObjectId:
        doc = {
            "company_name": company_name,
            "ticker": ticker,
            "original_filename": original_filename,
            "mime_type": mime_type,
            "file_path": file_path,
            "status": "processing",
            "error_message": None,
            "created_at": datetime.utcnow(),
            "financials": None,
            "actuals": None,
            "item8_excerpt": None,
            "extraction_meta": None,
            "insights": [],
        }
        result = await self._col.insert_one(doc)
        return result.inserted_id

    async def set_status(
        self,
        filing_id: ObjectId,
        status: FilingStatus,
        *,
        error_message: str | None = None,
        financials: FinancialsDocument | None = None,
        extraction_meta: ExtractionMeta | None = None,
        item8_excerpt: str | None = None,
        update_item8_excerpt: bool = False,
    ) -> None:
        update: dict[str, Any] = {"status": status, "error_message": error_message}
        if financials is not None:
            update["financials"] = financials.model_dump()
        if extraction_meta is not None:
            update["extraction_meta"] = extraction_meta.model_dump()
        if update_item8_excerpt:
            update["item8_excerpt"] = item8_excerpt
        await self._col.update_one({"_id": filing_id}, {"$set": update})

    async def get_raw_by_id(self, id_str: str) -> dict[str, Any] | None:
        return await self._col.find_one({"_id": _oid(id_str)})

    async def list_filings(self, limit: int = 50) -> list[FilingListItem]:
        cursor = self._col.find().sort("created_at", -1).limit(limit)
        return [_doc_to_list_item(doc) async for doc in cursor]

    async def get_by_id(self, id_str: str) -> FilingDetail | None:
        doc = await self._col.find_one({"_id": _oid(id_str)})
        if not doc:
            return None
        return _doc_to_detail(doc)

    async def set_actuals(
        self, id_str: str, payload: ActualFinancialsInput
    ) -> FilingDetail | None:
        filing_id = _oid(id_str)
        actuals = ActualFinancialsDocument(
            **payload.model_dump(),
            updated_at=datetime.utcnow(),
        )
        result = await self._col.update_one(
            {"_id": filing_id},
            {
                "$set": {
                    "actuals": actuals.model_dump(),
                    "company_name": payload.company_name.strip(),
                }
            },
        )
        if result.matched_count == 0:
            return None
        return await self.get_by_id(id_str)

    async def list_reextract_candidates(self) -> list[tuple[str, str]]:
        """(filing_id, company_name) for done/failed filings with a readable file on disk."""
        cursor = self._col.find({"status": {"$in": ["done", "failed"]}})
        out: list[tuple[str, str]] = []
        async for doc in cursor:
            file_path = doc.get("file_path")
            if file_path and Path(file_path).is_file():
                out.append((str(doc["_id"]), doc["company_name"]))
        out.sort(key=lambda row: row[1].lower())
        return out

    async def list_done_filings_with_financials(
        self,
    ) -> list[tuple[dict[str, Any], FinancialsDocument]]:
        cursor = self._col.find({"status": "done", "financials": {"$ne": None}})
        filings: list[tuple[dict[str, Any], FinancialsDocument]] = []
        async for doc in cursor:
            financials = parse_financials(doc.get("financials"))
            if financials:
                filings.append((doc, financials))
        return filings

    async def list_done_filings_for_dashboard(
        self,
    ) -> list[tuple[dict[str, Any], FinancialsDocument | None]]:
        cursor = self._col.find({"status": "done"})
        filings: list[tuple[dict[str, Any], FinancialsDocument | None]] = []
        async for doc in cursor:
            financials = parse_financials(doc.get("financials"))
            filings.append((doc, financials))
        return filings

    async def build_dashboard(self, fiscal_year: int | None = None) -> DashboardResponse:
        filings = await self.list_done_filings_for_dashboard()
        available_years: set[int] = set()
        for _doc, financials in filings:
            if financials is None:
                continue
            for period in financials.periods:
                available_years.add(period.fiscal_year)

        years_sorted = sorted(available_years, reverse=True)
        selected_year = (
            fiscal_year
            if fiscal_year is not None
            else (years_sorted[0] if years_sorted else None)
        )

        companies: list[DashboardCompanyRow] = []
        for doc, financials in filings:
            period = (
                period_for_year(financials.periods, selected_year)
                if financials is not None and selected_year is not None
                else None
            )
            if period is None:
                companies.append(
                    DashboardCompanyRow(
                        filing_id=str(doc["_id"]),
                        company_name=doc["company_name"],
                        ticker=doc.get("ticker"),
                    )
                )
                continue
            companies.append(
                DashboardCompanyRow(
                    filing_id=str(doc["_id"]),
                    company_name=doc["company_name"],
                    ticker=doc.get("ticker"),
                    latest_debt_maturity=metric_absolute(period.latest_debt_maturity),
                    best_segment_revenue=metric_absolute(period.best_segment_revenue),
                    non_us_total_assets=metric_absolute(period.non_us_total_assets),
                )
            )

        companies.sort(key=lambda c: c.company_name.lower())
        verification = build_verification_for_year(filings, selected_year)
        return DashboardResponse(
            fiscal_year=selected_year,
            available_years=years_sorted,
            companies=companies,
            verification=verification,
        )

    async def delete(self, id_str: str) -> bool:
        doc = await self._col.find_one({"_id": _oid(id_str)})
        if not doc:
            return False
        file_path = doc.get("file_path")
        if file_path:
            p = Path(file_path)
            if p.is_file():
                p.unlink(missing_ok=True)
        await self._col.delete_one({"_id": doc["_id"]})
        return True
