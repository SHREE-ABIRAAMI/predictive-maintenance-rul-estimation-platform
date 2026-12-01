"""
Phase 7: PostgreSQL + pgvector RAG Vector Store (with SQLite Vector Fallback).
Persists industrial knowledge base chunk embeddings for durable semantic retrieval:
- Uses native PostgreSQL `pgvector` extension (`vector(256)` + `<=>` cosine distance)
  when connected to PostgreSQL.
- Falls back cleanly to SQLAlchemy `knowledge_vectors` JSON embeddings in SQLite
  for zero-friction local dev and automated CI testing.
"""

import os
from typing import Any, Dict, List
import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import DATABASE_URL
from app.models.entities import KnowledgeVectorRecord
from app.services.rag.rag_engine import DocumentChunk, RetrievalResult, rag_service

EMBEDDING_DIM = 256


class PgVectorRAGStore:
    def __init__(self, embedding_dim: int = EMBEDDING_DIM):
        self.embedding_dim = embedding_dim
        self.vectorizer = HashingVectorizer(
            n_features=embedding_dim,
            ngram_range=(1, 2),
            alternate_sign=False,
            norm="l2",
            stop_words="english",
        )

    @property
    def is_postgres(self) -> bool:
        return "postgresql" in DATABASE_URL.lower()

    def embed_text(self, text_value: str) -> List[float]:
        vec = self.vectorizer.transform([text_value]).toarray()[0]
        return [round(float(v), 6) for v in vec]

    async def ensure_pgvector_schema(self, db: AsyncSession) -> None:
        if not self.is_postgres:
            return
        await db.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await db.execute(
            text(
                f"""
                CREATE TABLE IF NOT EXISTS knowledge_pgvectors (
                    chunk_id TEXT PRIMARY KEY,
                    doc_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    section TEXT NOT NULL,
                    content TEXT NOT NULL,
                    embedding vector({self.embedding_dim})
                )
                """
            )
        )
        await db.commit()

    async def reindex(self, db: AsyncSession) -> Dict[str, Any]:
        """Rebuilds knowledge base chunks and persists dense embeddings in vector store."""
        rag_service.build_index()
        chunks = rag_service.chunks

        if self.is_postgres:
            await self.ensure_pgvector_schema(db)
            await db.execute(text("DELETE FROM knowledge_pgvectors"))
            for c in chunks:
                emb = self.embed_text(c.content)
                vec_literal = "[" + ",".join(str(x) for x in emb) + "]"
                await db.execute(
                    text(
                        """
                        INSERT INTO knowledge_pgvectors
                        (chunk_id, doc_id, title, category, file_path, section, content, embedding)
                        VALUES (:chunk_id, :doc_id, :title, :category, :file_path, :section, :content, CAST(:embedding AS vector))
                        """
                    ),
                    {
                        "chunk_id": c.chunk_id,
                        "doc_id": c.doc_id,
                        "title": c.title,
                        "category": c.category,
                        "file_path": c.file_path,
                        "section": c.section,
                        "content": c.content,
                        "embedding": vec_literal,
                    },
                )
            await db.commit()
        else:
            existing = await db.execute(select(KnowledgeVectorRecord))
            for row in existing.scalars().all():
                await db.delete(row)
            await db.flush()

            for c in chunks:
                db.add(
                    KnowledgeVectorRecord(
                        chunk_id=c.chunk_id,
                        doc_id=c.doc_id,
                        title=c.title,
                        category=c.category,
                        file_path=c.file_path,
                        section=c.section,
                        content=c.content,
                        embedding=self.embed_text(c.content),
                    )
                )
            await db.commit()

        return await self.get_status(db)

    async def search(
        self, db: AsyncSession, query: str, top_k: int = 3, min_similarity: float = 0.05
    ) -> List[RetrievalResult]:
        """Executes cosine similarity retrieval against persisted vector store."""
        query_emb = self.embed_text(query)

        if self.is_postgres:
            await self.ensure_pgvector_schema(db)
            count_res = await db.execute(text("SELECT COUNT(*) FROM knowledge_pgvectors"))
            if (count_res.scalar() or 0) == 0:
                await self.reindex(db)
            vec_literal = "[" + ",".join(str(x) for x in query_emb) + "]"
            rows = await db.execute(
                text(
                    """
                    SELECT chunk_id, doc_id, title, category, file_path, section, content,
                           1 - (embedding <=> CAST(:qvec AS vector)) AS similarity
                    FROM knowledge_pgvectors
                    ORDER BY embedding <=> CAST(:qvec AS vector)
                    LIMIT :top_k
                    """
                ),
                {"qvec": vec_literal, "top_k": top_k},
            )
            results: List[RetrievalResult] = []
            for r in rows.mappings():
                sim = float(r["similarity"])
                if sim >= min_similarity:
                    results.append(
                        RetrievalResult(
                            chunk=DocumentChunk(
                                chunk_id=r["chunk_id"],
                                doc_id=r["doc_id"],
                                title=r["title"],
                                category=r["category"],
                                file_path=r["file_path"],
                                section=r["section"],
                                content=r["content"],
                            ),
                            similarity_score=round(sim, 3),
                        )
                    )
            return results

        # SQLite vector fallback
        res = await db.execute(select(KnowledgeVectorRecord))
        records = res.scalars().all()
        if not records:
            await self.reindex(db)
            res = await db.execute(select(KnowledgeVectorRecord))
            records = res.scalars().all()

        if not records:
            return []

        q_arr = np.array(query_emb, dtype=float)
        scored: List[RetrievalResult] = []
        for rec in records:
            vec = np.array(rec.embedding or [], dtype=float)
            if len(vec) != len(q_arr):
                continue
            sim = float(np.dot(q_arr, vec))
            if sim >= min_similarity:
                scored.append(
                    RetrievalResult(
                        chunk=DocumentChunk(
                            chunk_id=rec.chunk_id,
                            doc_id=rec.doc_id,
                            title=rec.title,
                            category=rec.category,
                            file_path=rec.file_path,
                            section=rec.section,
                            content=rec.content,
                        ),
                        similarity_score=round(sim, 3),
                    )
                )

        scored.sort(key=lambda item: item.similarity_score, reverse=True)
        return scored[:top_k]

    async def get_status(self, db: AsyncSession) -> Dict[str, Any]:
        if self.is_postgres:
            await self.ensure_pgvector_schema(db)
            count_res = await db.execute(text("SELECT COUNT(*) FROM knowledge_pgvectors"))
            chunk_count = int(count_res.scalar() or 0)
            backend_name = "postgresql+pgvector"
        else:
            count_res = await db.execute(select(func.count(KnowledgeVectorRecord.id)))
            chunk_count = int(count_res.scalar() or 0)
            backend_name = "sqlite+vector_store"

        return {
            "backend": backend_name,
            "embedding_dim": self.embedding_dim,
            "indexed_chunks": chunk_count,
            "pgvector_enabled": self.is_postgres,
        }


pgvector_store = PgVectorRAGStore()

