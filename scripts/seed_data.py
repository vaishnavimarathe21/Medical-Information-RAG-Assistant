"""
Seed Data Script — Fetch and ingest initial PubMed medical articles.

Usage:
    python -m scripts.seed_data

This will fetch ~200 articles across 10 medical topics and build
the FAISS index + SQLite metadata store.
"""

import sys
import os
import time
import logging

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.services.pubmed_fetcher import pubmed_fetcher
from backend.services.text_processor import text_processor
from backend.services.embedding_service import embedding_service
from backend.services.vector_store import vector_store
from backend.database.metadata_store import metadata_store
from backend.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Default medical topics to ingest
DEFAULT_TOPICS = [
    "diabetes mellitus",
    "hypertension",
    "asthma",
    "heart disease",
    "mental health disorders",
    "nutrition and diet",
    "cancer prevention",
    "vaccines immunization",
    "allergies",
    "sleep disorders"
]


def seed_data(
    topics: list[str] = None,
    max_per_topic: int = 20
):
    """
    Main seeding function. Fetches articles from PubMed,
    processes them, and builds the vector index.
    """
    topics = topics or DEFAULT_TOPICS

    print("=" * 60)
    print("🏥 Medical RAG Assistant — Data Seeding")
    print("=" * 60)
    print(f"Topics: {len(topics)}")
    print(f"Max articles per topic: {max_per_topic}")
    print(f"Expected total: ~{len(topics) * max_per_topic} articles")
    print(f"Embedding model: {settings.EMBEDDING_MODEL}")
    print(f"FAISS index path: {settings.FAISS_INDEX_PATH}")
    print(f"SQLite DB path: {settings.SQLITE_DB_PATH}")
    print("=" * 60)

    # Load embedding model
    print("\n📦 Loading embedding model...")
    embedding_service.load_model()
    print(f"✅ Model loaded (dimension: {embedding_service.get_dimension()})")

    # Initialize or load FAISS index
    if not vector_store.load_index():
        print("📊 Creating new FAISS index...")
        vector_store.create_index(embedding_service.get_dimension())
    else:
        print(f"📊 Loaded existing index ({vector_store.get_total_vectors()} vectors)")

    total_articles = 0
    total_chunks = 0
    start_time = time.time()

    for i, topic in enumerate(topics, 1):
        print(f"\n{'─' * 50}")
        print(f"📌 [{i}/{len(topics)}] Processing topic: {topic}")
        print(f"{'─' * 50}")

        # Fetch from PubMed (search review articles for higher quality)
        articles = pubmed_fetcher.fetch_articles(
            query=f"{topic}[Title/Abstract] AND review[pt]",
            max_results=max_per_topic
        )
        print(f"  📥 Fetched {len(articles)} articles")

        topic_chunks = 0
        for j, article in enumerate(articles, 1):
            # Store article metadata
            metadata_store.insert_article(article)
            total_articles += 1

            # Process into chunks
            chunks = text_processor.process_article(article)

            if not chunks:
                continue

            # Store chunks and collect IDs
            chunk_ids = []
            chunk_texts = []
            for chunk in chunks:
                chunk_id = metadata_store.insert_chunk(chunk)
                if chunk_id:
                    chunk_ids.append(chunk_id)
                    chunk_texts.append(chunk["text"])

            if chunk_texts:
                # Generate embeddings
                embeddings = embedding_service.embed_texts(chunk_texts)

                # Add to FAISS
                vector_store.add_vectors(embeddings, chunk_ids)
                topic_chunks += len(chunk_ids)
                total_chunks += len(chunk_ids)

            # Progress indicator
            if j % 5 == 0 or j == len(articles):
                print(f"  ⏳ Processed {j}/{len(articles)} articles ({topic_chunks} chunks)")

        print(f"  ✅ Topic complete: {len(articles)} articles → {topic_chunks} chunks")

    # Save the index
    print(f"\n💾 Saving FAISS index...")
    vector_store.save_index()

    elapsed = time.time() - start_time

    print("\n" + "=" * 60)
    print("🎉 Data Seeding Complete!")
    print("=" * 60)
    print(f"  ⏱️  Time elapsed: {elapsed:.1f}s")
    print(f"  📰 Total articles: {total_articles}")
    print(f"  🧩 Total chunks: {total_chunks}")
    print(f"  📊 FAISS vectors: {vector_store.get_total_vectors()}")
    print(f"  💾 Index saved to: {settings.FAISS_INDEX_PATH}")
    print(f"  🗄️  DB saved to: {settings.SQLITE_DB_PATH}")
    print("=" * 60)
    print("\nYou can now start the server with:")
    print("  python -m uvicorn backend.main:app --reload")
    print()


if __name__ == "__main__":
    seed_data()
