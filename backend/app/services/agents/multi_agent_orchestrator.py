"""
Phase 3: LangGraph Multi-Agent Workflow Orchestrator.
Coordinates 6 Specialized Agents:
1. DataQualityAgent: Validates sensor health, monotonic cycle sequences, and flags flatlines/spikes.
2. PredictiveAnalyticsAgent: Executes trained RUL models and Isolation Forest anomaly detector.
3. DiagnosticAgent: Hypothesizes failure modes, links multi-sensor signatures to physical components.
4. KnowledgeRetrievalAgent: Searches OEM manuals, SOPs, and extracts grounded citations.
5. MaintenancePlanningAgent: Generates prioritized action plans, evaluates cost exposure.
6. SupervisorAgent: Orchestrates state routing, enforces human approval gates for critical actions, and consolidates traces.
"""

import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from langgraph.graph import StateGraph, END

from app.services.agents.agent_schemas import (
    MaintenanceAgentWorkflowState, AgentStepTrace, HumanApprovalRequest
)
from app.services.agents.agent_tools import (
    tool_validate_sensor_data,
    tool_predict_rul_and_anomaly,
    tool_diagnose_failure_mode,
    tool_retrieve_maintenance_sop,
    tool_generate_maintenance_plan
)

# --- 1. Agent Node Functions ---

def data_quality_agent(state: MaintenanceAgentWorkflowState) -> MaintenanceAgentWorkflowState:
    """Agent 1: Inspects telemetry frames, checks data cleanliness, logs quality status."""
    eid = state.engine_id
    out = tool_validate_sensor_data(eid)
    
    passed = out.get("is_passed", False)
    flatlines = out.get("flatline_sensors", [])
    spikes = out.get("spikes_count", 0)
    summary = out.get("summary", "")

    state.data_quality_passed = passed
    state.flatline_sensors_found = flatlines
    state.spike_count_found = spikes
    state.validation_summary = summary

    trace = AgentStepTrace(
        step_id=len(state.execution_traces) + 1,
        agent_name="DataQualityAgent",
        action_type="TOOL_CALL",
        tool_name="tool_validate_sensor_data",
        tool_input={"engine_id": eid},
        tool_output=out,
        thought=(
            f"Validated telemetry for Engine #{eid}. Quality status: {'PASSED' if passed else 'FAIL'}. "
            f"Identified {len(flatlines)} flatlined sensors ({', '.join(flatlines[:3])}) and {spikes} spikes."
        ),
        status="SUCCESS" if passed else "WARNING",
        timestamp=datetime.utcnow().isoformat()
    )
    state.execution_traces.append(trace)
    return state


def predictive_analytics_agent(state: MaintenanceAgentWorkflowState) -> MaintenanceAgentWorkflowState:
    """Agent 2: Executes RUL inference and evaluates Isolation Forest anomaly score."""
    eid = state.engine_id
    pred_res = tool_predict_rul_and_anomaly(eid, model_name=state.model_used)

    state.current_cycle = pred_res.get("current_cycle", state.current_cycle)
    state.predicted_rul = pred_res.get("predicted_rul", 0.0)
    state.confidence_interval = pred_res.get("confidence_interval", [0.0, 0.0])
    state.is_anomalous = pred_res.get("is_anomalous", False)
    state.anomaly_score = pred_res.get("anomaly_score", 0.0)
    state.deviating_sensors = pred_res.get("deviating_sensors", [])

    trace = AgentStepTrace(
        step_id=len(state.execution_traces) + 1,
        agent_name="PredictiveAnalyticsAgent",
        action_type="TOOL_CALL",
        tool_name="tool_predict_rul_and_anomaly",
        tool_input={"engine_id": eid, "model_name": state.model_used},
        tool_output=pred_res,
        thought=(
            f"Computed RUL forecast: {state.predicted_rul} cycles (CI: [{state.confidence_interval[0]}, {state.confidence_interval[1]}]). "
            f"Anomaly severity: {round(state.anomaly_score * 100, 1)}% ({'ABNORMAL' if state.is_anomalous else 'NORMAL'}). "
            f"Key deviating sensors: {', '.join(state.deviating_sensors) or 'None'}."
        ),
        status="SUCCESS",
        timestamp=datetime.utcnow().isoformat()
    )
    state.execution_traces.append(trace)
    return state


def diagnostic_agent(state: MaintenanceAgentWorkflowState) -> MaintenanceAgentWorkflowState:
    """Agent 3: Evaluates sensor degradation dynamics against physical failure modes."""
    diag_res = tool_diagnose_failure_mode(state.deviating_sensors, state.anomaly_score)

    state.primary_fault_hypothesis = diag_res.get("primary_fault_code", "GEN-DEGRADATION")
    state.root_cause_candidates = diag_res.get("root_cause_candidates", [])
    state.diagnostic_confidence = diag_res.get("diagnostic_confidence", 0.5)

    trace = AgentStepTrace(
        step_id=len(state.execution_traces) + 1,
        agent_name="DiagnosticAgent",
        action_type="REASONING",
        tool_name="tool_diagnose_failure_mode",
        tool_input={"deviating_sensors": state.deviating_sensors, "anomaly_score": state.anomaly_score},
        tool_output=diag_res,
        thought=(
            f"Diagnosed failure hypothesis '{state.primary_fault_hypothesis}' with confidence {round(state.diagnostic_confidence * 100, 1)}%. "
            f"Likely root causes: {'; '.join(state.root_cause_candidates)}."
        ),
        status="SUCCESS",
        timestamp=datetime.utcnow().isoformat()
    )
    state.execution_traces.append(trace)
    return state


def knowledge_retrieval_agent(state: MaintenanceAgentWorkflowState) -> MaintenanceAgentWorkflowState:
    """Agent 4: Retrieves official OEM overhaul manuals, SOP grounding protocols, and citations."""
    query = f"overhaul grounding procedure for {state.primary_fault_hypothesis}"
    sop_res = tool_retrieve_maintenance_sop(query, state.primary_fault_hypothesis)

    state.retrieved_sop_id = sop_res.get("top_sop_id", "SOP-ENG-OPS-109")
    state.retrieved_citations = sop_res.get("citations", [])
    state.relevant_manual_sections = sop_res.get("relevant_sections", [])

    trace = AgentStepTrace(
        step_id=len(state.execution_traces) + 1,
        agent_name="KnowledgeRetrievalAgent",
        action_type="TOOL_CALL",
        tool_name="tool_retrieve_maintenance_sop",
        tool_input={"query": query, "fault_code": state.primary_fault_hypothesis},
        tool_output=sop_res,
        thought=(
            f"Retrieved official guidance protocol '{state.retrieved_sop_id}' with {len(state.retrieved_citations)} citations. "
            f"Found relevant technical documentation for {state.primary_fault_hypothesis}."
        ),
        status="SUCCESS",
        timestamp=datetime.utcnow().isoformat()
    )
    state.execution_traces.append(trace)
    return state


def maintenance_planning_agent(state: MaintenanceAgentWorkflowState) -> MaintenanceAgentWorkflowState:
    """Agent 5: Calculates multi-factor priority score, downtime cost exposure, and action plan."""
    plan_res = tool_generate_maintenance_plan(
        engine_id=state.engine_id,
        predicted_rul=state.predicted_rul,
        anomaly_score=state.anomaly_score,
        fault_code=state.primary_fault_hypothesis,
        top_sop=state.retrieved_sop_id
    )

    state.risk_level = plan_res.get("risk_level", "HEALTHY")
    state.calculated_priority_score = plan_res.get("priority_score", 0.0)
    state.estimated_downtime_cost = plan_res.get("estimated_downtime_cost", 0.0)
    state.prescribed_actions = plan_res.get("prescribed_actions", [])
    state.final_recommendation = plan_res.get("rationale", "")

    req_approval = plan_res.get("requires_human_approval", False)
    state.requires_human_approval = req_approval

    if req_approval:
        state.approval_request = HumanApprovalRequest(
            action_id=f"APP-{state.engine_id}-{int(datetime.utcnow().timestamp())}",
            engine_id=state.engine_id,
            action_type=plan_res.get("approval_action_type", "ENGINE_GROUNDING"),
            rationale=state.final_recommendation,
            severity=state.risk_level,
            estimated_downtime_cost=state.estimated_downtime_cost,
            is_approved=False
        )

    trace = AgentStepTrace(
        step_id=len(state.execution_traces) + 1,
        agent_name="MaintenancePlanningAgent",
        action_type="TOOL_CALL",
        tool_name="tool_generate_maintenance_plan",
        tool_input={"engine_id": state.engine_id, "predicted_rul": state.predicted_rul},
        tool_output=plan_res,
        thought=(
            f"Assigned Risk Tier '{state.risk_level}' with Priority Score {state.calculated_priority_score}/100. "
            f"Estimated downtime exposure: ${state.estimated_downtime_cost:,.2f}. "
            f"Requires Chief Engineer human approval: {req_approval}."
        ),
        status="SUCCESS",
        timestamp=datetime.utcnow().isoformat()
    )
    state.execution_traces.append(trace)
    return state


def supervisor_agent(state: MaintenanceAgentWorkflowState) -> MaintenanceAgentWorkflowState:
    """Agent 6: Supervisor & Orchestrator reviewing final state and enforcing safety approval gates."""
    if state.requires_human_approval and state.approval_request and not state.approval_request.is_approved:
        state.workflow_status = "AWAITING_APPROVAL"
        thought_msg = (
            f"CONSEQUENTIAL ACTION DETECTED: Grounding recommended for Engine #{state.engine_id}. "
            f"Workflow paused at safety gate. Human authorization from Chief Maintenance Engineer required."
        )
    else:
        state.workflow_status = "COMPLETED"
        thought_msg = f"Multi-Agent maintenance analysis concluded successfully for Engine #{state.engine_id}."

    trace = AgentStepTrace(
        step_id=len(state.execution_traces) + 1,
        agent_name="SupervisorAgent",
        action_type="CONCLUDED",
        tool_name="workflow_state_consolidator",
        tool_input={"workflow_id": state.workflow_id},
        tool_output={"status": state.workflow_status, "requires_approval": state.requires_human_approval},
        thought=thought_msg,
        status="SUCCESS",
        timestamp=datetime.utcnow().isoformat()
    )
    state.execution_traces.append(trace)
    return state

# --- 2. Conditional Routing Logic ---

def route_after_data_quality(state: MaintenanceAgentWorkflowState) -> str:
    """If critical sequence error occurs, abort; otherwise proceed to predictive analytics."""
    if not state.data_quality_passed and state.spike_count_found > 100:
        return "supervisor_agent"
    return "predictive_analytics_agent"

def route_after_prediction(state: MaintenanceAgentWorkflowState) -> str:
    """If engine is completely healthy (RUL > 115, anomaly < 0.15), skip deep diagnosis to save cycles."""
    if state.predicted_rul > 115.0 and state.anomaly_score < 0.15:
        return "maintenance_planning_agent"
    return "diagnostic_agent"

# --- 3. Build & Compile LangGraph StateGraph ---

def build_multi_agent_graph():
    graph = StateGraph(MaintenanceAgentWorkflowState)

    # Add Nodes
    graph.add_node("data_quality_agent", data_quality_agent)
    graph.add_node("predictive_analytics_agent", predictive_analytics_agent)
    graph.add_node("diagnostic_agent", diagnostic_agent)
    graph.add_node("knowledge_retrieval_agent", knowledge_retrieval_agent)
    graph.add_node("maintenance_planning_agent", maintenance_planning_agent)
    graph.add_node("supervisor_agent", supervisor_agent)

    # Set Entry Point
    graph.set_entry_point("data_quality_agent")

    # Dynamic Conditional Edges
    graph.add_conditional_edges(
        "data_quality_agent",
        route_after_data_quality,
        {
            "predictive_analytics_agent": "predictive_analytics_agent",
            "supervisor_agent": "supervisor_agent"
        }
    )

    graph.add_conditional_edges(
        "predictive_analytics_agent",
        route_after_prediction,
        {
            "diagnostic_agent": "diagnostic_agent",
            "maintenance_planning_agent": "maintenance_planning_agent"
        }
    )

    graph.add_edge("diagnostic_agent", "knowledge_retrieval_agent")
    graph.add_edge("knowledge_retrieval_agent", "maintenance_planning_agent")
    graph.add_edge("maintenance_planning_agent", "supervisor_agent")
    graph.add_edge("supervisor_agent", END)

    return graph.compile()

# Global compiled orchestrator
orchestrator = build_multi_agent_graph()

# In-memory registry of executed workflows
workflow_registry: Dict[str, MaintenanceAgentWorkflowState] = {}

def run_agentic_maintenance_workflow(engine_id: int, model_name: str = "RandomForest") -> MaintenanceAgentWorkflowState:
    """Instantiates and executes an end-to-end multi-agent workflow."""
    wf_id = f"WF-ENG-{engine_id}-{uuid.uuid4().hex[:6].upper()}"
    initial_state = MaintenanceAgentWorkflowState(
        workflow_id=wf_id,
        engine_id=engine_id,
        current_cycle=1,
        model_used=model_name,
        workflow_status="IN_PROGRESS"
    )

    final_state_dict = orchestrator.invoke(initial_state)
    # Cast back to Pydantic model
    final_state = MaintenanceAgentWorkflowState(**final_state_dict) if isinstance(final_state_dict, dict) else final_state_dict
    workflow_registry[wf_id] = final_state
    return final_state

