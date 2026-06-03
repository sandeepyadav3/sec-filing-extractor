from datetime import datetime
from typing import Any

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config import settings
from app.db.collections import PROMPT_REFINEMENTS
from app.schemas.refinement import (
    RefinementReextractStats,
    RefinementRun,
    RefinementYearSnapshot,
)


class RefinementRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self._col = db[PROMPT_REFINEMENTS]

    async def insert_run(
        self,
        description: str,
        reextract: RefinementReextractStats,
        year_snapshots: list[RefinementYearSnapshot],
    ) -> RefinementRun:
        doc: dict[str, Any] = {
            "description": description.strip(),
            "created_at": datetime.utcnow(),
            "model": settings.openai_model,
            "reextract": reextract.model_dump(),
            "year_snapshots": [s.model_dump() for s in year_snapshots],
        }
        result = await self._col.insert_one(doc)
        return _doc_to_run({**doc, "_id": result.inserted_id})

    async def list_runs(self, limit: int = 50) -> list[RefinementRun]:
        cursor = self._col.find().sort("created_at", -1).limit(limit)
        return [_doc_to_run(doc) async for doc in cursor]


def _doc_to_run(doc: dict[str, Any]) -> RefinementRun:
    return RefinementRun(
        id=str(doc["_id"]),
        description=doc["description"],
        created_at=doc["created_at"],
        model=doc.get("model", ""),
        reextract=RefinementReextractStats.model_validate(doc["reextract"]),
        year_snapshots=[
            RefinementYearSnapshot.model_validate(s)
            for s in doc.get("year_snapshots", [])
        ],
    )
