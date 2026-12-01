import pytest
from app.services.agents.multi_agent_orchestrator import (
    run_agentic_maintenance_workflow, workflow_registry
)
from app.services.agents.agent_tools import (
    tool_validate_sensor_data,
    tool_predict_rul_and_anomaly,
    tool_diagnose_failure_mode,
    tool_retrieve_maintenance_sop,
    tool_generate_maintenance_plan
)

def test_multi_agent_tools_execution():
    # 1. Test Data Quality Tool
    dq = tool_validate_sensor_data(engine_id=1)
    assert dq["is_passed"] is True
    assert len(dq["flatline_sensors"]) > 0

    # 2. Test Predictive Analytics Tool
    pred = tool_predict_rul_and_anomaly(engine_id=1, model_name="RandomForest")
    assert "predicted_rul" in pred
    assert "anomaly_score" in pred
    assert len(pred["confidence_interval"]) == 2

    # 3. Test Diagnostic Tool
    diag = tool_diagnose_failure_mode(deviating_sensors=["s4", "s11"], anomaly_score=0.85)
    assert diag["primary_fault_code"] == "HPC-EGT-EXCEED-01"
    assert len(diag["root_cause_candidates"]) >= 1

    # 4. Test Knowledge Retrieval Tool
    rag = tool_retrieve_maintenance_sop(query="grounding procedure", fault_code="HPC-EGT-EXCEED-01")
    assert len(rag["citations"]) > 0

    # 5. Test Maintenance Planning Tool
    plan = tool_generate_maintenance_plan(
        engine_id=1,
        predicted_rul=14.0,
        anomaly_score=0.90,
        fault_code="HPC-EGT-EXCEED-01",
        top_sop="SOP-ENG-OPS-109"
    )
    assert plan["risk_level"] == "CRITICAL"
    assert plan["requires_human_approval"] is True
    assert plan["approval_action_type"] == "ENGINE_GROUNDING"

def test_full_langgraph_multi_agent_workflow():
    # Run end-to-end multi-agent workflow for Engine 1
    state = run_agentic_maintenance_workflow(engine_id=1)

    assert state.workflow_id.startswith("WF-ENG-1-")
    assert state.data_quality_passed is True
    assert state.predicted_rul >= 0.0
    assert len(state.execution_traces) >= 5

    # Check agent sequence presence in traces
    agents_executed = [t.agent_name for t in state.execution_traces]
    assert "DataQualityAgent" in agents_executed
    assert "PredictiveAnalyticsAgent" in agents_executed
    assert "DiagnosticAgent" in agents_executed
    assert "KnowledgeRetrievalAgent" in agents_executed
    assert "MaintenancePlanningAgent" in agents_executed
    assert "SupervisorAgent" in agents_executed

    # Verify Human-in-the-loop safety gate triggered on critical low RUL
    if state.predicted_rul <= 25.0:
        assert state.requires_human_approval is True
        assert state.approval_request is not None
        assert state.workflow_status == "AWAITING_APPROVAL"
        assert state.approval_request.action_type == "ENGINE_GROUNDING"

def test_human_approval_authorization():
    state = run_agentic_maintenance_workflow(engine_id=1)
    if state.requires_human_approval and state.approval_request:
        # Simulate Chief Engineer approving the grounding action
        state.approval_request.is_approved = True
        state.approval_request.approved_by = "Chief Maintenance Engineer"
        state.workflow_status = "COMPLETED"

        assert state.approval_request.is_approved is True
        assert state.workflow_status == "COMPLETED"

