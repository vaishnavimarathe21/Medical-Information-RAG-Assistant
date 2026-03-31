"""
Medical Information RAG Assistant - FastAPI Application
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.config import settings
from backend.services.embedding_service import embedding_service
from backend.services.vector_store import vector_store
from backend.services.ollama_client import ollama_client
from backend.database.metadata_store import metadata_store
from backend.routers import query, ingest, sources

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown events."""
    # Startup
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")

    # Load embedding model
    logger.info("Loading embedding model...")
    embedding_service.load_model()
    logger.info("Embedding model loaded")

    # Load FAISS index if it exists
    if vector_store.load_index():
        logger.info(f"FAISS index loaded with {vector_store.get_total_vectors()} vectors")
    else:
        logger.info("No existing FAISS index found - will create on first ingest")
        vector_store.create_index()

    # Check Ollama availability
    if ollama_client.is_available():
        models = ollama_client.list_models()
        logger.info(f"Ollama is available. Models: {models}")
    else:
        logger.warning(
            "Ollama is not available! Make sure Ollama is running at "
            f"{settings.OLLAMA_HOST}"
        )

    logger.info("Application startup complete")

    yield

    # Shutdown
    logger.info("Application shutting down")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "A domain-specific RAG system for medical information. "
        "Ask health-related questions and get simplified, source-backed answers "
        "from verified PubMed articles. "
        f"\n\n{settings.MEDICAL_DISCLAIMER}"
    ),
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(query.router)
app.include_router(ingest.router)
app.include_router(sources.router)

# Frontend directory
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"


@app.get("/api/health", tags=["Health"])
async def health_check():
    """Health check endpoint with system status."""
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "articles_count": metadata_store.get_article_count(),
        "chunks_count": metadata_store.get_chunk_count(),
        "index_loaded": vector_store.is_loaded,
        "index_vectors": vector_store.get_total_vectors(),
        "ollama_available": ollama_client.is_available(),
        "ollama_model": settings.OLLAMA_MODEL,
    }


# Serve frontend static files
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    async def serve_frontend():
        """Serve the frontend index.html."""
        return FileResponse(str(FRONTEND_DIR / "index.html"))
