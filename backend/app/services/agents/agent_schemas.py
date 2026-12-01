"""
Phase 3: Multi-Agent System Tools and Typed Schemas.
Provides genuine deterministic and callable tools for the 6 specialized agents:
1. Data Quality Tools (validate sensor frames, check sequences, detect spikes).
2. Predictive Analytics Tools (call trained RUL models, compute confidence intervals).
3. Diagnostic Tools (evaluate multi-sensor degradation signatures, distinguish correlation vs cause).
4. Knowledge Retrieval Tools (search OEM manuals, SOPs, fault codes, extract citations).
5. Maintenance Planning Tools (calculate priority scores, downtime exposure, schedule recommendations).
6. Human Approval & Safety Tools (gate consequential shutdown/grounding actions).
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

# --- Shared Multi-Agent State Definition ---

class AgentStepTrace(BaseModel):
    step_id: int
    agent_name: str
    action_type: str  # TOOL_CALL, REASONING, ROUTING, CONCLUDED
    tool_name: Optional[str] = None
    tool_input: Optional[Dict[str, Any]] = None
    tool_output: Optional[Dict[str, Any]] = None
    thought: str
    status: str = "SUCCESS"
    timestamp: str

class HumanApprovalRequest(BaseModel):
    action_id: str
    engine_id: int
    action_type: str  # ENGINE_GROUNDING, EMERGENCY_OVERHAUL, DISPATCH_RESTRICTION
    rationale: str
    severity: str
    estimated_downtime_cost: float
    required_role: str = "CHIEF_MAINTENANCE_ENGINEER"
    is_approved: bool = False
    approved_by: Optional[str] = None
    comments: Optional[str] = None

class MaintenanceAgentWorkflowState(BaseModel):
    workflow_id: str
    engine_id: int
    current_cycle: int
    # Data Quality Agent Outputs
    data_quality_passed: bool = True
    flatline_sensors_found: List[str] = []
    spike_count_found: int = 0
    validation_summary: str = ""
    # Predictive Analytics Agent Outputs
    predicted_rul: float = 0.0
    confidence_interval: List[float] = [0.0, 0.0]
    anomaly_score: float = 0.0
    is_anomalous: bool = False
    model_used: str = "RandomForest"
    # Diagnostic Agent Outputs
    primary_fault_hypothesis: str = ""
    deviating_sensors: List[str] = []
    root_cause_candidates: List[str] = []
    diagnostic_confidence: float = 0.0
    # Knowledge Retrieval Agent Outputs
    retrieved_sop_id: str = ""
    retrieved_citations: List[Dict[str, Any]] = []
    relevant_manual_sections: List[str] = []
    # Maintenance Planning Agent Outputs
    calculated_priority_score: float = 0.0
    risk_level: str = "HEALTHY"
    estimated_downtime_cost: float = 0.0
    prescribed_actions: List[str] = []
    final_recommendation: str = ""
    # Orchestrator & Safety Outputs
    requires_human_approval: bool = False
    approval_request: Optional[HumanApprovalRequest] = None
    execution_traces: List[AgentStepTrace] = []
    workflow_status: str = "PENDING"  # IN_PROGRESS, AWAITING_APPROVAL, COMPLETED, FAILED
    error_message: Optional[str] = None

