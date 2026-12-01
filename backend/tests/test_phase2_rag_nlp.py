import pytest
from app.services.rag.rag_engine import rag_service
from app.services.rag.copilot_service import copilot_service, CopilotQueryRequest
from app.services.nlp.nlp_service import nlp_service
from app.services.rag.eval_framework import rag_evaluator

def test_knowledge_base_indexing():
    rag_service.build_index()
    assert rag_service.is_indexed is True
    assert len(rag_service.chunks) > 0

    # Retrieve HPC manual content
    results = rag_service.retrieve("HPC blade tip clearance overhaul feeler gauge", top_k=2)
    assert len(results) > 0
    top_chunk = results[0].chunk
    assert "TS-ENG-HPC-402" in top_chunk.doc_id

def test_copilot_grounded_answer_with_citations():
    req = CopilotQueryRequest(
        query="What is the grounding procedure when RUL falls below 25 cycles?",
        engine_id=1,
        predicted_rul=18.5,
        risk_level="CRITICAL",
        contributing_sensors=["s4", "s11"]
    )
    import asyncio
    resp = asyncio.run(copilot_service.answer_query(req))
    assert resp.grounded_in_docs is True
    assert len(resp.citations) > 0
    # Check that citation has valid doc_id
    doc_ids = [c.doc_id for c in resp.citations]
    assert "SOP-ENG-OPS-109" in doc_ids
    # Check that answer contains key safety terms
    assert "Lockout" in resp.answer or "LOTO" in resp.answer or "CB-701" in resp.answer

def test_industrial_nlp_extraction():
    log_text = (
        "Engine #14 had high exhaust gas temperature. Sensor s4 drifted 35 °R. "
        "Primary fault logged: HPC-EGT-EXCEED-01. Requested borescope inspection of compressor."
    )
    res = nlp_service.analyze_maintenance_log(log_text)
    assert res.engine_id == "14"
    assert "HPC-EGT-EXCEED-01" in res.primary_fault_code
    assert "COMPRESSOR" in [c.upper() for c in res.affected_components]
    assert "s4" in res.identified_sensors
    assert len(res.maintenance_actions_prescribed) > 0

def test_rag_evaluation_benchmark():
    import asyncio
    eval_rep = asyncio.run(rag_evaluator.run_evaluation())
    assert eval_rep.total_eval_queries >= 3
    assert eval_rep.retrieval_accuracy >= 75.0
    assert eval_rep.mean_groundedness >= 60.0
    assert eval_rep.citation_accuracy >= 75.0

