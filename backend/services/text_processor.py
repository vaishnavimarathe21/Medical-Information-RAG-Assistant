"""
Text processing service for cleaning and chunking medical text.
"""

import re
import logging
from typing import Optional

from backend.config import settings

logger = logging.getLogger(__name__)


class TextProcessor:
    """Handles text cleaning and chunking for medical documents."""

    def __init__(
        self,
        chunk_size: int = settings.CHUNK_SIZE,
        chunk_overlap: int = settings.CHUNK_OVERLAP
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def clean_text(self, text: str) -> str:
        """
        Clean and normalize medical text.
        
        Args:
            text: Raw text to clean
            
        Returns:
            Cleaned text string
        """
        if not text:
            return ""

        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)

        # Remove special control characters
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)

        # Normalize quotes
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace(''', "'").replace(''', "'")

        # Remove HTML tags if any
        text = re.sub(r'<[^>]+>', '', text)

        return text.strip()

    def chunk_text(
        self,
        text: str,
        metadata: Optional[dict] = None
    ) -> list[dict]:
        """
        Split text into overlapping chunks, preserving sentence boundaries.
        
        Args:
            text: Text to chunk
            metadata: Optional metadata to attach to each chunk
            
        Returns:
            List of chunk dictionaries with text and metadata
        """
        if not text:
            return []

        text = self.clean_text(text)
        sentences = self._split_into_sentences(text)

        chunks = []
        current_chunk = ""
        chunk_index = 0

        for sentence in sentences:
            # If adding this sentence would exceed chunk size
            if len(current_chunk) + len(sentence) > self.chunk_size and current_chunk:
                chunk_data = {
                    "text": current_chunk.strip(),
                    "chunk_index": chunk_index,
                }
                if metadata:
                    chunk_data.update(metadata)
                chunks.append(chunk_data)
                chunk_index += 1

                # Keep overlap by starting with the end of the previous chunk
                overlap_text = current_chunk[-self.chunk_overlap:] if len(current_chunk) > self.chunk_overlap else current_chunk
                # Find sentence boundary in overlap
                last_period = overlap_text.rfind('.')
                if last_period > 0:
                    overlap_text = overlap_text[last_period + 1:]
                current_chunk = overlap_text.strip() + " " + sentence
            else:
                current_chunk = (current_chunk + " " + sentence).strip()

        # Don't forget the last chunk
        if current_chunk.strip():
            chunk_data = {
                "text": current_chunk.strip(),
                "chunk_index": chunk_index,
            }
            if metadata:
                chunk_data.update(metadata)
            chunks.append(chunk_data)

        logger.info(f"Created {len(chunks)} chunks from text of length {len(text)}")
        return chunks

    def _split_into_sentences(self, text: str) -> list[str]:
        """Split text into sentences using regex."""
        # Split on sentence-ending punctuation followed by space and uppercase
        sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', text)
        # Also split on very long runs without punctuation
        result = []
        for sentence in sentences:
            if len(sentence) > self.chunk_size:
                # Force split on any period, semicolon, or at max length
                sub_parts = re.split(r'(?<=[.;])\s+', sentence)
                result.extend(sub_parts)
            else:
                result.append(sentence)
        return [s.strip() for s in result if s.strip()]

    def process_article(self, article: dict) -> list[dict]:
        """
        Process a single article into chunks with metadata.
        
        Args:
            article: Article dict with 'pmid', 'title', 'abstract', etc.
            
        Returns:
            List of chunk dictionaries
        """
        # Combine title and abstract for richer context
        full_text = f"{article.get('title', '')}. {article.get('abstract', '')}"

        metadata = {
            "pmid": article.get("pmid", ""),
            "source_title": article.get("title", ""),
        }

        return self.chunk_text(full_text, metadata)


# Singleton instance
text_processor = TextProcessor()
