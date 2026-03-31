"""
RAG Pipeline - Orchestrates retrieval and generation for medical Q&A.
"""

import logging

from backend.config import settings
from backend.services.embedding_service import embedding_service
from backend.services.vector_store import vector_store
from backend.services.ollama_client import ollama_client
from backend.database.metadata_store import metadata_store

logger = logging.getLogger(__name__)

MEDICAL_PROMPT_TEMPLATE = """You are a helpful medical information assistant. You provide simplified, easy-to-understand explanations based ONLY on the provided medical sources.

IMPORTANT RULES:
- Only use information from the provided sources below
- If the sources don't contain relevant information, say "I don't have enough information in my sources to fully answer this question" and share what you can
- Always reference which source(s) you used by their number (e.g., [Source 1])
- Use simple, plain language that a non-medical person can easily understand
- Break down complex medical terms when you use them
- Never provide personal diagnosis or specific treatment recommendations
- Always remind users to consult a healthcare professional for personal medical advice
- Structure your answer with clear paragraphs

MEDICAL SOURCES:
{context}

USER QUESTION: {question}

Please provide a clear, simplified explanation based on the sources above. Remember to cite your sources and remind the user to consult a healthcare professional."""


class RAGPipeline:
    """Orchestrates the full RAG flow for medical question answering."""

    def __init__(self):
        self.prompt_template = MEDICAL_PROMPT_TEMPLATE

    def answer_question(self, question: str) -> dict:
        """
        Full RAG pipeline: embed query → search → build context → generate answer.
        
        Args:
            question: User's medical question
            
        Returns:
            Dictionary with answer, sources, and disclaimer
        """
        logger.info(f"Processing question: {question[:100]}...")

        # Step 1: Embed the query
        query_embedding = embedding_service.embed_query(question)

        # Step 2: Search FAISS for similar chunks
        search_results = vector_store.search(
            query_embedding,
            top_k=settings.TOP_K_RESULTS
        )

        if not search_results:
            return {
                "answer": (
                    "I couldn't find any relevant medical information in my knowledge base "
                    "to answer your question. This might be because the topic hasn't been "
                    "ingested yet. Please try a different question or ingest more medical data."
                ),
                "sources": [],
                "disclaimer": settings.MEDICAL_DISCLAIMER,
                "query": question
            }

        # Step 3: Fetch chunk text and article metadata
        chunk_ids = [chunk_id for chunk_id, _ in search_results]
        score_map = {chunk_id: score for chunk_id, score in search_results}
        chunks_with_articles = metadata_store.get_chunks_with_articles(chunk_ids)

        # Step 4: Build context string with numbered sources
        context_parts = []
        sources = []
        seen_pmids = set()

        for i, chunk_data in enumerate(chunks_with_articles, 1):
            context_parts.append(
                f"[Source {i}] (Title: {chunk_data['title']}, "
                f"Journal: {chunk_data['journal']}, "
                f"Published: {chunk_data['pub_date']})\n"
                f"{chunk_data['chunk_text']}\n"
            )

            # Build unique source citations
            pmid = chunk_data["pmid"]
            if pmid not in seen_pmids:
                seen_pmids.add(pmid)
                sources.append({
                    "title": chunk_data["title"],
                    "authors": chunk_data["authors"],
                    "journal": chunk_data["journal"],
                    "pub_date": chunk_data["pub_date"],
                    "pmid": pmid,
                    "url": chunk_data["url"],
                    "relevance_score": round(
                        score_map.get(chunk_data["chunk_id"], 0.0), 4
                    )
                })

        context = "\n".join(context_parts)

        # Step 5: Build the augmented prompt
        prompt = self.prompt_template.format(
            context=context,
            question=question
        )

        # Step 6: Generate answer with Ollama
        answer = ollama_client.generate(prompt)

        # Step 7: Return formatted response
        return {
            "answer": answer,
            "sources": sources,
            "disclaimer": settings.MEDICAL_DISCLAIMER,
            "query": question
        }

    def ingest_articles(
        self,
        topics: list[str],
        max_per_topic: int = 20
    ) -> dict:
        """
        Ingest articles from PubMed for given topics.
        
        Args:
            topics: List of medical topics to fetch
            max_per_topic: Max articles per topic
            
        Returns:
            Dictionary with ingestion stats
        """
        from backend.services.pubmed_fetcher import pubmed_fetcher
        from backend.services.text_processor import text_processor

        total_articles = 0
        total_chunks = 0

        for topic in topics:
            logger.info(f"Ingesting topic: {topic}")

            # Fetch articles from PubMed
            articles = pubmed_fetcher.fetch_articles(
                query=f"{topic}[Title/Abstract] AND review[pt]",
                max_results=max_per_topic
            )

            for article in articles:
                # Store article metadata
                metadata_store.insert_article(article)
                total_articles += 1

                # Process into chunks
                chunks = text_processor.process_article(article)

                if not chunks:
                    continue

                # Store chunks and get IDs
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
                    total_chunks += len(chunk_ids)

            logger.info(
                f"Topic '{topic}': {len(articles)} articles, "
                f"running total chunks: {total_chunks}"
            )

        # Save the FAISS index to disk
        vector_store.save_index()

        return {
            "articles_fetched": total_articles,
            "chunks_created": total_chunks,
            "status": "completed",
            "topics_processed": topics
        }


# Singleton instance
rag_pipeline = RAGPipeline()
