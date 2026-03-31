"""
Configuration module for the Medical RAG Assistant.
Uses Pydantic BaseSettings for environment variable management.
"""

import os
from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    # Application
    APP_NAME: str = "Medical Information RAG Assistant"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Ollama
    OLLAMA_HOST: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3"
    OLLAMA_TIMEOUT: int = 120
    OLLAMA_TEMPERATURE: float = 0.3
    OLLAMA_TOP_P: float = 0.9

    # Embedding Model
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384

    # FAISS
    FAISS_INDEX_PATH: str = str(Path(__file__).parent / "data" / "faiss_index")

    # SQLite
    SQLITE_DB_PATH: str = str(Path(__file__).parent / "data" / "medical.db")

    # Text Processing
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50

    # RAG
    TOP_K_RESULTS: int = 5

    # PubMed
    PUBMED_EMAIL: str = "your-email@example.com"
    PUBMED_MAX_PER_TOPIC: int = 20

    # Medical Disclaimer
    MEDICAL_DISCLAIMER: str = (
        "⚠️ DISCLAIMER: This information is provided for educational purposes only. "
        "It is NOT a substitute for professional medical advice, diagnosis, or treatment. "
        "Always seek the advice of your physician or other qualified health provider "
        "with any questions you may have regarding a medical condition. "
        "Never disregard professional medical advice or delay in seeking it "
        "because of something you have read here."
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
