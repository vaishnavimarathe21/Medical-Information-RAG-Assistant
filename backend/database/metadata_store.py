"""
SQLite metadata storage for articles and chunks.
"""

import sqlite3
import logging
from pathlib import Path
from typing import Optional

from backend.config import settings

logger = logging.getLogger(__name__)


class MetadataStore:
    """SQLite-backed storage for article metadata and chunk mappings."""

    def __init__(self, db_path: str = settings.SQLITE_DB_PATH):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        """Get a database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Initialize database tables."""
        conn = self._get_conn()
        try:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS articles (
                    pmid TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    abstract TEXT,
                    authors TEXT,
                    journal TEXT,
                    pub_date TEXT,
                    url TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS chunks (
                    chunk_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pmid TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    chunk_text TEXT NOT NULL,
                    source_title TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (pmid) REFERENCES articles(pmid),
                    UNIQUE(pmid, chunk_index)
                );

                CREATE INDEX IF NOT EXISTS idx_chunks_pmid ON chunks(pmid);
            """)
            conn.commit()
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise
        finally:
            conn.close()

    def insert_article(self, article: dict) -> bool:
        """
        Insert an article into the database. Skips if PMID already exists.
        
        Returns:
            True if inserted, False if already exists
        """
        conn = self._get_conn()
        try:
            conn.execute(
                """
                INSERT OR IGNORE INTO articles (pmid, title, abstract, authors, journal, pub_date, url)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    article["pmid"],
                    article["title"],
                    article.get("abstract", ""),
                    article.get("authors", ""),
                    article.get("journal", ""),
                    article.get("pub_date", ""),
                    article.get("url", ""),
                )
            )
            conn.commit()
            return conn.total_changes > 0
        except Exception as e:
            logger.error(f"Error inserting article {article.get('pmid')}: {e}")
            return False
        finally:
            conn.close()

    def insert_chunk(self, chunk: dict) -> Optional[int]:
        """
        Insert a chunk and return its chunk_id.
        
        Returns:
            The chunk_id if inserted, None if already exists or error
        """
        conn = self._get_conn()
        try:
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO chunks (pmid, chunk_index, chunk_text, source_title)
                VALUES (?, ?, ?, ?)
                """,
                (
                    chunk["pmid"],
                    chunk["chunk_index"],
                    chunk["text"],
                    chunk.get("source_title", ""),
                )
            )
            conn.commit()
            if cursor.lastrowid:
                return cursor.lastrowid
            else:
                # Already exists, fetch existing ID
                row = conn.execute(
                    "SELECT chunk_id FROM chunks WHERE pmid = ? AND chunk_index = ?",
                    (chunk["pmid"], chunk["chunk_index"])
                ).fetchone()
                return row["chunk_id"] if row else None
        except Exception as e:
            logger.error(f"Error inserting chunk: {e}")
            return None
        finally:
            conn.close()

    def get_chunk_by_id(self, chunk_id: int) -> Optional[dict]:
        """Get a chunk by its ID."""
        conn = self._get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM chunks WHERE chunk_id = ?", (chunk_id,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_article_by_pmid(self, pmid: str) -> Optional[dict]:
        """Get an article by its PMID."""
        conn = self._get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM articles WHERE pmid = ?", (pmid,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_chunks_with_articles(self, chunk_ids: list[int]) -> list[dict]:
        """
        Get chunks with their associated article metadata.
        
        Returns:
            List of dicts with chunk + article info
        """
        if not chunk_ids:
            return []

        conn = self._get_conn()
        try:
            placeholders = ",".join("?" for _ in chunk_ids)
            rows = conn.execute(
                f"""
                SELECT c.chunk_id, c.chunk_text, c.chunk_index, c.source_title,
                       a.pmid, a.title, a.authors, a.journal, a.pub_date, a.url
                FROM chunks c
                JOIN articles a ON c.pmid = a.pmid
                WHERE c.chunk_id IN ({placeholders})
                """,
                chunk_ids
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_all_articles(
        self,
        page: int = 1,
        per_page: int = 20,
        topic_filter: Optional[str] = None
    ) -> tuple[list[dict], int]:
        """
        Get all articles with pagination.
        
        Returns:
            Tuple of (articles list, total count)
        """
        conn = self._get_conn()
        try:
            if topic_filter:
                count_row = conn.execute(
                    "SELECT COUNT(*) as cnt FROM articles WHERE title LIKE ?",
                    (f"%{topic_filter}%",)
                ).fetchone()
                total = count_row["cnt"]

                rows = conn.execute(
                    """
                    SELECT * FROM articles WHERE title LIKE ?
                    ORDER BY created_at DESC LIMIT ? OFFSET ?
                    """,
                    (f"%{topic_filter}%", per_page, (page - 1) * per_page)
                ).fetchall()
            else:
                count_row = conn.execute(
                    "SELECT COUNT(*) as cnt FROM articles"
                ).fetchone()
                total = count_row["cnt"]

                rows = conn.execute(
                    "SELECT * FROM articles ORDER BY created_at DESC LIMIT ? OFFSET ?",
                    (per_page, (page - 1) * per_page)
                ).fetchall()

            return [dict(row) for row in rows], total
        finally:
            conn.close()

    def get_article_count(self) -> int:
        """Get total number of articles."""
        conn = self._get_conn()
        try:
            row = conn.execute("SELECT COUNT(*) as cnt FROM articles").fetchone()
            return row["cnt"]
        finally:
            conn.close()

    def get_chunk_count(self) -> int:
        """Get total number of chunks."""
        conn = self._get_conn()
        try:
            row = conn.execute("SELECT COUNT(*) as cnt FROM chunks").fetchone()
            return row["cnt"]
        finally:
            conn.close()


# Singleton instance
metadata_store = MetadataStore()
