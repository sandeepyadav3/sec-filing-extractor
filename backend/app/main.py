from app.bootstrap import ensure_dependencies

ensure_dependencies()

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient

from app.config import settings
from app.db.indexes import ensure_indexes
from app.routers import dashboard_router, filings_router, refinements_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = AsyncIOMotorClient(settings.mongodb_uri)
    app.state.mongodb_client = client
    app.state.database = client[settings.mongodb_db]
    await ensure_indexes(app.state.database)

    uploads = Path(__file__).resolve().parents[1] / "storage" / "uploads"
    uploads.mkdir(parents=True, exist_ok=True)

    yield
    client.close()


app = FastAPI(title="sandeep-segmental", lifespan=lifespan)

app.include_router(filings_router)
app.include_router(dashboard_router)
app.include_router(refinements_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/api/db-check")
async def db_check(request: Request):
    db = request.app.state.database
    await db.command("ping")
    return {"db": "ok", "database": settings.mongodb_db}
