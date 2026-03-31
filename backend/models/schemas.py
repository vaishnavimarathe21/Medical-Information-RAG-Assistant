"""
Pydantic schemas for API request/response models.
"""

from pydantic import BaseModel, Field
from typing import Optional


class QueryRequest(BaseModel):
    """Request model for medical question queries."""
    question: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        description="The medical question to ask",
        json_schema_extra={"example": "What are the symptoms of diabetes?"}
    )


class Source(BaseModel):
    """Represents a source citation from PubMed."""
    title: str
    authors: str
    journal: str
    pub_date: str
    pmid: str
    url: str
    relevance_score: float = Field(
        ...,
        description="Similarity score (lower is more relevant for L2 distance)"
    )


class QueryResponse(BaseModel):
    """Response model for medical question queries."""
    answer: str
    sources: list[Source]
    disclaimer: str
    query: str


class IngestRequest(BaseModel):
    """Request model for data ingestion."""
    topics: list[str] = Field(
        default=[
            "diabetes", "hypertension", "asthma", "heart disease",
            "mental health", "nutrition", "cancer prevention",
            "vaccines", "allergies", "sleep disorders"
        ],
        description="Medical topics to fetch articles for"
    )
    max_per_topic: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Maximum articles to fetch per topic"
    )


class IngestResponse(BaseModel):
    """Response model for data ingestion."""
    articles_fetched: int
    chunks_created: int
    status: str
    topics_processed: list[str]


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    app_name: str
    version: str
    articles_count: int
    chunks_count: int
    index_loaded: bool
    ollama_available: bool


class SourceListResponse(BaseModel):
    """Response model for listing sources."""
    sources: list[dict]
    total: int
    page: int
    per_page: int
