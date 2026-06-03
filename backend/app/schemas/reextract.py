from typing import Literal

from pydantic import BaseModel


class ReextractResultItem(BaseModel):
    filing_id: str
    company_name: str
    status: Literal["success", "failed"]
    error_message: str | None = None


class ReextractAllResponse(BaseModel):
    total: int
    succeeded: int
    failed: int
    results: list[ReextractResultItem]
    refinement_id: str | None = None
