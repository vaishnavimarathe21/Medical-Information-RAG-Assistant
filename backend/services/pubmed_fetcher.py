"""
PubMed article fetcher using NCBI E-utilities via Biopython.
Fetches medical article abstracts and metadata from PubMed.
"""

import time
import logging
from typing import Optional
from Bio import Entrez

from backend.config import settings

logger = logging.getLogger(__name__)


class PubMedFetcher:
    """Fetches medical articles from PubMed using E-utilities API."""

    def __init__(self):
        Entrez.email = settings.PUBMED_EMAIL

    def fetch_articles(
        self,
        query: str,
        max_results: int = 20
    ) -> list[dict]:
        """
        Fetch articles from PubMed for a given query.
        
        Args:
            query: Search query string (e.g., "diabetes treatment")
            max_results: Maximum number of articles to fetch
            
        Returns:
            List of article dictionaries with metadata
        """
        articles = []

        try:
            # Step 1: Search for article IDs
            logger.info(f"Searching PubMed for: '{query}' (max: {max_results})")
            search_handle = Entrez.esearch(
                db="pubmed",
                term=query,
                retmax=max_results,
                sort="relevance",
                usehistory="y"
            )
            search_results = Entrez.read(search_handle)
            search_handle.close()

            id_list = search_results.get("IdList", [])
            if not id_list:
                logger.warning(f"No articles found for query: '{query}'")
                return articles

            logger.info(f"Found {len(id_list)} articles for '{query}'")

            # Step 2: Fetch full article details in batches
            batch_size = 10
            for start in range(0, len(id_list), batch_size):
                batch_ids = id_list[start:start + batch_size]

                try:
                    fetch_handle = Entrez.efetch(
                        db="pubmed",
                        id=",".join(batch_ids),
                        rettype="xml",
                        retmode="xml"
                    )
                    records = Entrez.read(fetch_handle)
                    fetch_handle.close()

                    # Parse each article
                    for article_data in records.get("PubmedArticle", []):
                        parsed = self._parse_article(article_data)
                        if parsed and parsed.get("abstract"):
                            articles.append(parsed)

                    # Rate limiting: NCBI allows 3 requests/second
                    time.sleep(0.4)

                except Exception as e:
                    logger.error(f"Error fetching batch starting at {start}: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error searching PubMed for '{query}': {e}")

        logger.info(f"Successfully fetched {len(articles)} articles for '{query}'")
        return articles

    def _parse_article(self, article_data: dict) -> Optional[dict]:
        """Parse a single PubMed article record into a clean dictionary."""
        try:
            medline = article_data.get("MedlineCitation", {})
            article = medline.get("Article", {})
            pmid = str(medline.get("PMID", ""))

            # Title
            title = str(article.get("ArticleTitle", ""))

            # Abstract
            abstract_parts = article.get("Abstract", {}).get("AbstractText", [])
            if abstract_parts:
                abstract = " ".join(str(part) for part in abstract_parts)
            else:
                abstract = ""

            # Authors
            author_list = article.get("AuthorList", [])
            authors = []
            for author in author_list[:5]:  # Limit to first 5 authors
                last_name = author.get("LastName", "")
                first_name = author.get("ForeName", "")
                if last_name:
                    authors.append(f"{last_name} {first_name}".strip())
            authors_str = ", ".join(authors)
            if len(author_list) > 5:
                authors_str += " et al."

            # Journal
            journal_info = article.get("Journal", {})
            journal = str(journal_info.get("Title", "Unknown Journal"))

            # Publication Date
            pub_date_info = article.get("Journal", {}).get(
                "JournalIssue", {}
            ).get("PubDate", {})
            year = pub_date_info.get("Year", "")
            month = pub_date_info.get("Month", "")
            pub_date = f"{year} {month}".strip() if year else "Unknown"

            # URL
            url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"

            return {
                "pmid": pmid,
                "title": title,
                "abstract": abstract,
                "authors": authors_str,
                "journal": journal,
                "pub_date": pub_date,
                "url": url
            }

        except Exception as e:
            logger.error(f"Error parsing article: {e}")
            return None


# Singleton instance
pubmed_fetcher = PubMedFetcher()
