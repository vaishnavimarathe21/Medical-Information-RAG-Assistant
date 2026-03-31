"""
Query router - Handles medical question queries.
"""

from fastapi import APIRouter, HTTPException

from backend.models.schemas import QueryRequest, QueryResponse
from backend.services.rag_pipeline import rag_pipeline

router = APIRouter(prefix="/api", tags=["Query"])


@router.post(
    "/query",
    response_model=QueryResponse,
    summary="Ask a medical question",
    description="Submit a health-related question and receive a simplified, source-backed answer."
)
async def query_medical_info(request: QueryRequest):
    """Process a medical question through the RAG pipeline."""
    question = request.question.strip()

    if len(question) < 3:
        raise HTTPException(
            status_code=400,
            detail="Question must be at least 3 characters long."
        )

    try:
        result = rag_pipeline.answer_question(question)
        return QueryResponse(**result)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing question: {str(e)}"
        )
