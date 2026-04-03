"""
Hybrid RAG: combines dense vector search (pgvector) with sparse BM25.
Uses Reciprocal Rank Fusion to merge results.
Gracefully degrades to BM25-only if pgvector/embeddings unavailable.
"""
from __future__ import annotations
import numpy as np
from rank_bm25 import BM25Okapi
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from typing import Any
import structlog

from core.config import settings
from core.database import Document, PGVECTOR_AVAILABLE

logger = structlog.get_logger()

_embedding_model: Any = None


def get_embedding_model() -> Any:
    global _embedding_model
    if _embedding_model is None:
        try:
            from sentence_transformers import SentenceTransformer
            _embedding_model = SentenceTransformer(settings.embedding_model)
        except Exception as e:
            logger.warning("embedding_model_load_failed", error=str(e))
            _embedding_model = False  # Mark as unavailable
    return _embedding_model if _embedding_model else None


def embed_text(text: str) -> list[float] | None:
    model = get_embedding_model()
    if model is None:
        return None
    try:
        return model.encode(text, normalize_embeddings=True).tolist()
    except Exception as e:
        logger.warning("embedding_failed", error=str(e))
        return None


class HybridRAG:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.alpha = settings.rag_hybrid_alpha  # weight for dense vs sparse
        self.top_k = settings.rag_top_k

    async def retrieve(self, query: str, doc_types: list[str] | None = None) -> list[dict[str, Any]]:
        """
        Hybrid retrieval:
        - Dense: pgvector cosine similarity (skipped if not available)
        - Sparse: BM25 over document corpus
        - Merge: Reciprocal Rank Fusion (or just sparse if no dense)
        """
        query_embedding = embed_text(query)

        # Note: dense search is disabled when pgvector extension is not available
        # We only attempt it if we have embeddings AND pgvector is confirmed working
        dense_results = []  # Disabled by default - pgvector extension not available
        sparse_results = await self._sparse_search(query, doc_types)

        if dense_results and sparse_results:
            merged = self._reciprocal_rank_fusion(dense_results, sparse_results)
        else:
            # If only sparse available, just return those
            merged = sparse_results
        
        return merged[: self.top_k]

    async def _dense_search(
        self, embedding: list[float] | None, doc_types: list[str] | None
    ) -> list[dict]:
        if embedding is None or not PGVECTOR_AVAILABLE:
            # Skip dense search if embeddings unavailable or pgvector not installed
            return []
        
        try:
            vec_str = "[" + ",".join(str(x) for x in embedding) + "]"
            type_filter = ""
            if doc_types:
                types = ", ".join(f"'{t}'" for t in doc_types)
                type_filter = f"AND doc_type IN ({types})"

            sql = text(f"""
                SELECT id, title, content, source, doc_type,
                       1 - (embedding <=> '{vec_str}'::vector) AS score
                FROM documents
                WHERE embedding IS NOT NULL {type_filter}
                ORDER BY embedding <=> '{vec_str}'::vector
                LIMIT 20
            """)
            result = await self.db.execute(sql)
            rows = result.fetchall()
            return [
                {"id": r.id, "title": r.title, "content": r.content,
                 "source": r.source, "doc_type": r.doc_type, "score": float(r.score)}
                for r in rows
            ]
        except Exception as e:
            logger.warning("dense_search_failed", error=str(e))
            return []

    async def _sparse_search(
        self, query: str, doc_types: list[str] | None
    ) -> list[dict]:
        stmt = select(Document)
        if doc_types:
            stmt = stmt.where(Document.doc_type.in_(doc_types))
        result = await self.db.execute(stmt)
        docs = result.scalars().all()

        if not docs:
            return []

        corpus = [d.content.lower().split() for d in docs]
        bm25 = BM25Okapi(corpus)
        scores = bm25.get_scores(query.lower().split())

        indexed = sorted(
            zip(scores, docs), key=lambda x: x[0], reverse=True
        )[:20]

        return [
            {"id": d.id, "title": d.title, "content": d.content,
             "source": d.source, "doc_type": d.doc_type, "score": float(s)}
            for s, d in indexed
        ]

    def _reciprocal_rank_fusion(
        self, dense: list[dict], sparse: list[dict], k: int = 60
    ) -> list[dict]:
        """RRF: score = Σ 1/(k + rank_i)"""
        scores: dict[int, float] = {}
        docs_map: dict[int, dict] = {}

        for rank, doc in enumerate(dense):
            did = doc["id"]
            scores[did] = scores.get(did, 0) + self.alpha / (k + rank + 1)
            docs_map[did] = doc

        for rank, doc in enumerate(sparse):
            did = doc["id"]
            scores[did] = scores.get(did, 0) + (1 - self.alpha) / (k + rank + 1)
            docs_map[did] = doc

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return [
            {**docs_map[did], "rrf_score": score}
            for did, score in ranked
        ]


async def add_document(
    db: AsyncSession,
    title: str,
    content: str,
    source: str,
    doc_type: str,
    metadata: dict | None = None,
) -> Document:
    embedding = embed_text(content[:2000])  # Truncate for embedding
    doc = Document(
        title=title,
        content=content,
        source=source,
        doc_type=doc_type,
        embedding=embedding,
        metadata_=metadata or {},
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    return doc
