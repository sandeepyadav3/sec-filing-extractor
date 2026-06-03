from fastapi import APIRouter, Request

from app.schemas.refinement import RefinementRunListResponse
from app.services.refinement_repo import RefinementRepository

router = APIRouter(prefix="/api/refinements", tags=["refinements"])


def _get_repo(request: Request) -> RefinementRepository:
    return RefinementRepository(request.app.state.database)


@router.get("")
async def list_refinements(request: Request) -> RefinementRunListResponse:
    repo = _get_repo(request)
    runs = await repo.list_runs()
    return RefinementRunListResponse(runs=runs)
