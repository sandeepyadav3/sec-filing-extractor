from pydantic import BaseModel


class SourcePreviewLine(BaseModel):
    text: str
    is_primary: bool = False


class SourcePreviewResponse(BaseModel):
    lines: list[SourcePreviewLine]
    image_available: bool
    quote: str | None = None
