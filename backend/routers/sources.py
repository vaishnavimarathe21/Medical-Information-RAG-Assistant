"""
Sources router - Lists ingested medical sources.
"""

from fastapi import APIRouter, Query

from backend.models.schemas import SourceListResponse
from backend.database.metadata_store import metadata_store

router = APIRouter(prefix="/api", tags=["Sources"])


@router.get(
    "/sources",
    response_model=SourceListResponse,
    summary="List ingested sources",
    description="Get a paginated list of all ingested medical articles."
)
async def list_sources(
    page: int = Query(default=1, ge=1, description="Page number"),
    per_page: int = Query(default=20, ge=1, le=100, description="Items per page"),
    topic: str = Query(default=None, description="Filter by topic keyword")
):
    """List all ingested medical article sources."""
    articles, total = metadata_store.get_all_articles(
        page=page,
        per_page=per_page,
        topic_filter=topic
    )

    return SourceListResponse(
        sources=articles,
        total=total,
        page=page,
        per_page=per_page
    )
