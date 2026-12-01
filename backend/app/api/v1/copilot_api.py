"""
Phase 2 REST API Endpoints:
1. Knowledge Base document listing and uploading.
2. Maintenance Copilot query with grounded citations and engine telemetry context.
3. Industrial NLP entity extraction and work order analysis.
4. RAG evaluation benchmark execution.
"""

import os
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.auth_service import AuthenticatedUser, UserRole, auth_service, require_roles
from app.services.rag.copilot_service import copilot_service, CopilotQueryRequest, CopilotQueryResponse
from app.services.rag.pgvector_store import pgvector_store
from app.services.rag.rag_engine import rag_service
from app.services.nlp.nlp_service import nlp_service, WorkOrderExtractionResult
from app.services.rag.eval_framework import rag_evaluator, RAGEvaluationReport

rag_router = APIRouter()

class NLPAnalysisRequest(BaseModel):
    raw_text: str

@rag_router.get("/knowledge/documents")
def list_knowledge_documents():
    """Lists indexed industrial manuals, SOPs, and fault guides."""
    if not rag_service.is_indexed:
        rag_service.build_index()
    
    unique_docs = {}
    for chunk in rag_service.chunks:
        if chunk.doc_id not in unique_docs:
            unique_docs[chunk.doc_id] = {
                "doc_id": chunk.doc_id,
                "title": chunk.title,
                "category": chunk.category,
                "file_path": chunk.file_path,
                "chunk_count": 0
            }
        unique_docs[chunk.doc_id]["chunk_count"] += 1

    return {
        "total_documents": len(unique_docs),
        "total_chunks": len(rag_service.chunks),
        "documents": list(unique_docs.values())
    }

@rag_router.post("/copilot/chat", response_model=CopilotQueryResponse)
async def query_maintenance_copilot(req: CopilotQueryRequest):
    """
    Queries LLM Maintenance Copilot with semantic RAG retrieval,
    incorporating real-time engine telemetry and returning full citations.
    """
    return await copilot_service.answer_query(req)

@rag_router.post("/nlp/analyze-work-order", response_model=WorkOrderExtractionResult)
def analyze_work_order(req: NLPAnalysisRequest):
    """
    Extracts technical entities, fault codes, sensors, and prescribed actions
    from unstructured technician logs.
    """
    return nlp_service.analyze_maintenance_log(req.raw_text)

@rag_router.get("/rag/evaluate", response_model=RAGEvaluationReport)
async def evaluate_rag_pipeline():
    """
    Runs automated benchmark suite evaluating retrieval precision,
    groundedness faithfulness, and citation accuracy.
    """
    return await rag_evaluator.run_evaluation()


@rag_router.get("/knowledge/vector-status")
async def get_vector_store_status(db: AsyncSession = Depends(get_db)):
    """Reports active vector store backend (PostgreSQL+pgvector or SQLite vector store) and chunk count."""
    return await pgvector_store.get_status(db)


@rag_router.post("/knowledge/reindex")
async def reindex_knowledge_vectors(
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(
        require_roles(UserRole.RELIABILITY_ENGINEER, UserRole.CHIEF_ENGINEER, UserRole.ADMIN)
    ),
):
    """Rebuilds and persists knowledge base chunk embeddings in pgvector/SQLite vector store."""
    status_res = await pgvector_store.reindex(db)
    await auth_service.record_audit(
        db=db,
        actor_username=current_user.username,
        actor_role=current_user.role.value,
        action="VECTOR_REINDEX",
        resource="/api/v1/knowledge/reindex",
        audit_status="SUCCESS",
        details=status_res,
    )
    return {"status": "reindexed", **status_res}


@rag_router.get("/knowledge/vector-search")
async def search_knowledge_vectors(
    query: str = Query(..., min_length=2),
    top_k: int = Query(default=3, ge=1, le=10),
    db: AsyncSession = Depends(get_db),
):
    """Executes dense cosine similarity search against persisted pgvector/SQLite vectors."""
    results = await pgvector_store.search(db=db, query=query, top_k=top_k)
    return {
        "query": query,
        "count": len(results),
        "results": [r.model_dump() for r in results],
    }

