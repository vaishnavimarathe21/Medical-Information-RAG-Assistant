"""
FAISS vector store for storing and searching document embeddings.
"""

import os
import logging
import numpy as np
import faiss
from pathlib import Path

from backend.config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """Manages the FAISS vector index for similarity search."""

    def __init__(self, index_path: str = settings.FAISS_INDEX_PATH):
        self.index_path = index_path
        self.index: faiss.IndexIDMap = None
        self._ensure_directory()

    def _ensure_directory(self):
        """Ensure the index directory exists."""
        Path(self.index_path).mkdir(parents=True, exist_ok=True)

    @property
    def index_file(self) -> str:
        return os.path.join(self.index_path, "medical.index")

    @property
    def is_loaded(self) -> bool:
        return self.index is not None

    def create_index(self, dimension: int = settings.EMBEDDING_DIMENSION):
        """
        Create a new FAISS index.
        
        Args:
            dimension: Vector dimension (must match embedding model output)
        """
        logger.info(f"Creating new FAISS index with dimension {dimension}")
        base_index = faiss.IndexFlatIP(dimension)  # Inner Product (cosine sim with normalized vectors)
        self.index = faiss.IndexIDMap(base_index)
        logger.info("FAISS index created")

    def add_vectors(
        self,
        vectors: np.ndarray,
        ids: list[int]
    ):
        """
        Add vectors to the index with associated IDs.
        
        Args:
            vectors: Numpy array of shape (n, dimension)
            ids: List of integer IDs (chunk_ids from SQLite)
        """
        if self.index is None:
            self.create_index(vectors.shape[1])

        ids_array = np.array(ids, dtype=np.int64)
        self.index.add_with_ids(vectors, ids_array)
        logger.info(f"Added {len(ids)} vectors to index (total: {self.index.ntotal})")

    def search(
        self,
        query_vector: np.ndarray,
        top_k: int = settings.TOP_K_RESULTS
    ) -> list[tuple[int, float]]:
        """
        Search the index for the most similar vectors.
        
        Args:
            query_vector: Query embedding of shape (1, dimension)
            top_k: Number of results to return
            
        Returns:
            List of (chunk_id, distance_score) tuples
        """
        if self.index is None or self.index.ntotal == 0:
            logger.warning("Index is empty or not loaded")
            return []

        # Ensure correct shape
        if query_vector.ndim == 1:
            query_vector = query_vector.reshape(1, -1)

        # Clamp top_k to available vectors
        top_k = min(top_k, self.index.ntotal)

        distances, indices = self.index.search(query_vector, top_k)

        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx != -1:  # FAISS returns -1 for empty results
                results.append((int(idx), float(dist)))

        logger.info(f"Search returned {len(results)} results")
        return results

    def save_index(self):
        """Save the FAISS index to disk."""
        if self.index is None:
            logger.warning("No index to save")
            return

        self._ensure_directory()
        faiss.write_index(self.index, self.index_file)
        logger.info(f"Index saved to {self.index_file} ({self.index.ntotal} vectors)")

    def load_index(self) -> bool:
        """
        Load the FAISS index from disk.
        
        Returns:
            True if loaded successfully, False otherwise
        """
        if not os.path.exists(self.index_file):
            logger.warning(f"Index file not found: {self.index_file}")
            return False

        try:
            self.index = faiss.read_index(self.index_file)
            logger.info(
                f"Index loaded from {self.index_file} ({self.index.ntotal} vectors)"
            )
            return True
        except Exception as e:
            logger.error(f"Error loading index: {e}")
            return False

    def get_total_vectors(self) -> int:
        """Get the total number of indexed vectors."""
        if self.index is None:
            return 0
        return self.index.ntotal


# Singleton instance
vector_store = VectorStore()
