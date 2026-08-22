# agent/Knowledge_RAG/qdrant_client.py
# Qdrant client wrapper with automatic local in-memory fallback.

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional
from config.logger import logger
from constants import QDRANT_URL, QDRANT_API_KEY, QDRANT_COLLECTION

class ExamVectorStore:
    """Vector database interface for Gujarat Exam syllabus and PYQ grounding."""

    def __init__(self):
        self.qdrant_client = None
        self.collection_name = QDRANT_COLLECTION
        self.local_documents: List[Dict[str, Any]] = []
        self._init_client()

    def _init_client(self) -> None:
        """Initializes connection to Qdrant if URL is configured, else uses fallback."""
        if QDRANT_URL:
            try:
                from qdrant_client import QdrantClient
                self.qdrant_client = QdrantClient(
                    url=QDRANT_URL,
                    api_key=QDRANT_API_KEY if QDRANT_API_KEY else None,
                    timeout=5.0
                )
                logger.info(f"Connected to Qdrant at {QDRANT_URL}")
            except Exception as e:
                logger.warning(f"Could not connect to Qdrant ({e}). Using local in-memory fallback store.")
                self.qdrant_client = None
        else:
            logger.info("QDRANT_URL not configured. Using local in-memory knowledge store.")

    def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        """Adds syllabus and PYQ items to the store."""
        for doc in documents:
            self.local_documents.append(doc)

    async def search(
        self,
        query: str,
        exam_id: Optional[str] = None,
        subject: Optional[str] = None,
        topic: Optional[str] = None,
        language: str = "gu",
        top_k: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Retrieves top relevant syllabus / PYQ grounding items.
        """
        # If Qdrant is connected, try querying Qdrant
        if self.qdrant_client:
            try:
                # In full deployment with embeddings, Qdrant search is called here
                pass
            except Exception as e:
                logger.error(f"Qdrant query failed: {e}. Falling back to local store.")

        # Local fallback search with keyword and metadata matching
        results = []
        q_lower = query.lower()
        sub_lower = (subject or "").lower()
        top_lower = (topic or "").lower()

        for doc in self.local_documents:
            score = 0
            doc_subj = str(doc.get("subject", "")).lower()
            doc_topic = str(doc.get("topic", "")).lower()
            doc_text = str(doc.get("text", "")).lower()

            if exam_id and doc.get("exam_id") == exam_id:
                score += 2
            if sub_lower and (sub_lower in doc_subj or doc_subj in sub_lower):
                score += 3
            if top_lower and (top_lower in doc_topic or doc_topic in top_lower):
                score += 4
            if any(word in doc_text for word in q_lower.split() if len(word) > 3):
                score += 2

            if score > 0:
                results.append((score, doc))

        results.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in results[:top_k]]

vector_store = ExamVectorStore()
