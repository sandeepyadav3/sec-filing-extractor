from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db.collections import FILINGS, PROMPT_REFINEMENTS


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    col = db[FILINGS]
    await col.create_index([("created_at", -1)])
    await col.create_index([("ticker", 1), ("created_at", -1)])
    await col.create_index([("status", 1)])

    refinements = db[PROMPT_REFINEMENTS]
    await refinements.create_index([("created_at", -1)])
