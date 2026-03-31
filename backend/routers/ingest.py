"""
Ingest router - Handles data ingestion from PubMed.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks

from backend.models.schemas import IngestRequest, IngestResponse
from backend.services.rag_pipeline import rag_pipeline

router = APIRouter(prefix="/api", tags=["Ingestion"])


@router.post(
    "/ingest",
    response_model=IngestResponse,
    summary="Ingest medical articles",
    description="Fetch and ingest medical articles from PubMed for specified topics."
)
async def ingest_medical_data(request: IngestRequest):
    """Ingest medical articles from PubMed."""
    if not request.topics:
        raise HTTPException(
            status_code=400,
            detail="At least one topic must be specified."
        )

    try:
        result = rag_pipeline.ingest_articles(
            topics=request.topics,
            max_per_topic=request.max_per_topic
        )
        return IngestResponse(**result)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error during ingestion: {str(e)}"
        )
