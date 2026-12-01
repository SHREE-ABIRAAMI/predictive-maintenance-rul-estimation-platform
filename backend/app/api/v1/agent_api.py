"""
Phase 3 REST API Endpoints:
1. Trigger Multi-Agent Maintenance Analysis.
2. Retrieve Workflow Execution Traces and Agent Step Logs.
3. Submit Human Approval for Consequential Maintenance Actions (e.g., Engine Grounding).
4. List Executed Multi-Agent Workflows.
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.auth_service import AuthenticatedUser, UserRole, auth_service, require_roles
from app.services.agents.multi_agent_orchestrator import (
    run_agentic_maintenance_workflow, workflow_registry
)
from app.services.agents.agent_schemas import (
    MaintenanceAgentWorkflowState, HumanApprovalRequest
)

agent_router = APIRouter()

class TriggerWorkflowRequest(BaseModel):
    engine_id: int
    model_name: Optional[str] = "RandomForest"

class ApproveActionRequest(BaseModel):
    workflow_id: str
    approved: bool
    approved_by: str = "Chief Engineer"
    comments: Optional[str] = None

@agent_router.post("/agents/workflow/trigger", response_model=MaintenanceAgentWorkflowState)
def trigger_agent_workflow(req: TriggerWorkflowRequest):
    """
    Executes LangGraph Multi-Agent coordination across all 6 specialized agents:
    Data Quality -> Predictive Analytics -> Diagnostics -> Knowledge Retrieval -> Maintenance Planning -> Supervisor.
    """
    try:
        final_state = run_agentic_maintenance_workflow(
            engine_id=req.engine_id,
            model_name=req.model_name or "RandomForest"
        )
        return final_state
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Multi-Agent Workflow execution failed: {str(e)}")

@agent_router.get("/agents/workflows", response_model=List[Dict[str, Any]])
def list_agent_workflows():
    """Lists history of executed multi-agent maintenance workflows."""
    results = []
    for wid, state in workflow_registry.items():
        results.append({
            "workflow_id": state.workflow_id,
            "engine_id": state.engine_id,
            "current_cycle": state.current_cycle,
            "predicted_rul": state.predicted_rul,
            "risk_level": state.risk_level,
            "priority_score": state.calculated_priority_score,
            "status": state.workflow_status,
            "requires_human_approval": state.requires_human_approval,
            "step_count": len(state.execution_traces),
            "primary_fault": state.primary_fault_hypothesis
        })
    return results

@agent_router.get("/agents/workflow/{workflow_id}", response_model=MaintenanceAgentWorkflowState)
def get_agent_workflow(workflow_id: str):
    """Retrieves full execution state, tool outputs, and traces for a workflow."""
    if workflow_id not in workflow_registry:
        raise HTTPException(status_code=404, detail=f"Workflow {workflow_id} not found")
    return workflow_registry[workflow_id]

@agent_router.post("/agents/workflow/approve", response_model=MaintenanceAgentWorkflowState)
async def approve_consequential_action(
    req: ApproveActionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_roles(UserRole.CHIEF_ENGINEER, UserRole.ADMIN)),
):
    """
    Human-in-the-loop approval gate. Chief Engineer explicitly authorizes
    or rejects high-consequence operations (e.g. Engine Grounding / Overhaul).
    """
    if req.workflow_id not in workflow_registry:
        raise HTTPException(status_code=404, detail=f"Workflow {req.workflow_id} not found")

    state = workflow_registry[req.workflow_id]
    if not state.requires_human_approval or not state.approval_request:
        raise HTTPException(status_code=400, detail="Workflow does not require human approval")

    approver_label = (
        current_user.full_name if current_user.is_authenticated else req.approved_by
    )
    state.approval_request.is_approved = req.approved
    state.approval_request.approved_by = approver_label
    state.approval_request.comments = req.comments or ("Authorized by Chief Engineer." if req.approved else "Rejected by Chief Engineer.")

    if req.approved:
        state.workflow_status = "COMPLETED"
    else:
        state.workflow_status = "ACTION_REJECTED"

    await auth_service.record_audit(
        db=db,
        actor_username=current_user.username,
        actor_role=current_user.role.value,
        action="HITL_GROUNDING_DECISION",
        resource=f"workflow:{req.workflow_id}:engine:{state.engine_id}",
        audit_status="SUCCESS",
        details={"approved": req.approved, "approved_by": approver_label},
    )

    return state

