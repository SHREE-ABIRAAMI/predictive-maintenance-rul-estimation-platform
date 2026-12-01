import React, { useState } from 'react';
import {
  Network,
  Play,
  CheckCircle2,
  AlertTriangle,
  Clock,
  ShieldCheck,
  ChevronRight,
  Database,
  Cpu,
  Activity,
  BookOpen,
  Calendar,
  Lock,
} from 'lucide-react';
import { api } from '../api/client';

interface AgentStepTrace {
  step_id: number;
  agent_name: string;
  action_type: string;
  tool_name: string;
  tool_input: any;
  tool_output: any;
  thought: string;
  status: string;
  timestamp: string;
}

interface HumanApprovalRequest {
  action_id: string;
  engine_id: number;
  action_type: string;
  rationale: string;
  severity: string;
  estimated_downtime_cost: number;
  required_role: string;
  is_approved: boolean;
  approved_by?: string;
  comments?: string;
}

interface WorkflowState {
  workflow_id: string;
  engine_id: number;
  current_cycle: number;
  data_quality_passed: boolean;
  predicted_rul: number;
  confidence_interval: number[];
  anomaly_score: number;
  is_anomalous: boolean;
  primary_fault_hypothesis: string;
  root_cause_candidates: string[];
  retrieved_sop_id: string;
  retrieved_citations: any[];
  calculated_priority_score: number;
  risk_level: string;
  estimated_downtime_cost: number;
  prescribed_actions: string[];
  final_recommendation: string;
  requires_human_approval: boolean;
  approval_request?: HumanApprovalRequest;
  execution_traces: AgentStepTrace[];
  workflow_status: string;
}

interface MultiAgentWorkflowPanelProps {
  selectedEngineId: number;
  onRefreshFleet: () => void;
}

export const MultiAgentWorkflowPanel: React.FC<MultiAgentWorkflowPanelProps> = ({
  selectedEngineId,
  onRefreshFleet,
}) => {
  const [workflowState, setWorkflowState] = useState<WorkflowState | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [selectedTrace, setSelectedTrace] = useState<AgentStepTrace | null>(null);
  const [approvalComment, setApprovalComment] = useState('');

  const handleTriggerWorkflow = async () => {
    setIsRunning(true);
    setSelectedTrace(null);
    try {
      const res = await api.triggerAgentWorkflow(selectedEngineId);
      setWorkflowState(res);
      if (res.execution_traces && res.execution_traces.length > 0) {
        setSelectedTrace(res.execution_traces[res.execution_traces.length - 1]);
      }
    } catch (e: any) {
      alert(`Workflow trigger failed: ${e.message}`);
    } finally {
      setIsRunning(false);
    }
  };

  const handleApproval = async (approved: boolean) => {
    if (!workflowState) return;
    try {
      const res = await api.approveAction({
        workflow_id: workflowState.workflow_id,
        approved: approved,
        approved_by: 'Chief Maintenance Engineer',
        comments: approvalComment || (approved ? 'Authorized grounding.' : 'Rejected action.'),
      });
      setWorkflowState(res);
      onRefreshFleet();
    } catch (e: any) {
      alert(`Approval submission failed: ${e.message}`);
    }
  };

  const agentNodes = [
    { name: 'DataQualityAgent', icon: Database, label: '1. Ingestion & Quality' },
    { name: 'PredictiveAnalyticsAgent', icon: Cpu, label: '2. ML RUL & Anomaly' },
    { name: 'DiagnosticAgent', icon: Activity, label: '3. Physics Diagnostics' },
    { name: 'KnowledgeRetrievalAgent', icon: BookOpen, label: '4. SOP & Manuals RAG' },
    { name: 'MaintenancePlanningAgent', icon: Calendar, label: '5. Priority & Cost Plan' },
    { name: 'SupervisorAgent', icon: ShieldCheck, label: '6. Supervisor Safety Gate' },
  ];

  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-5">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-3">
        <div className="flex items-center space-x-2.5">
          <div className="p-1.5 rounded-lg bg-purple-500/20 text-purple-400">
            <Network className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h2 className="text-sm font-semibold text-white font-mono uppercase tracking-wider">
                LangGraph Multi-Agent Orchestrator
              </h2>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-purple-500/10 text-purple-400 border border-purple-500/30 font-mono font-semibold">
                PHASE 3 ACTIVE
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              Coordinated Autonomous Agents with Dynamic Routing & Human Approval Gate
            </p>
          </div>
        </div>

        <button
          onClick={handleTriggerWorkflow}
          disabled={isRunning}
          className="flex items-center space-x-2 px-4 py-2 rounded-lg text-xs font-semibold bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white transition-all shadow-md shadow-purple-600/20 disabled:opacity-50"
        >
          <Play className={`w-3.5 h-3.5 ${isRunning ? 'animate-spin' : ''}`} />
          <span>{isRunning ? 'Orchestrating Agents...' : `Run Agents on Engine #${selectedEngineId}`}</span>
        </button>
      </div>

      {/* Multi-Agent Pipeline Graph Visualizer */}
      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-2">
        {agentNodes.map((node, idx) => {
          const Icon = node.icon;
          const isExecuted = workflowState?.execution_traces.some(
            (t) => t.agent_name.toLowerCase() === node.name.toLowerCase()
          );
          return (
            <div
              key={idx}
              className={`p-2.5 rounded-lg border text-center transition-all ${
                isExecuted
                  ? 'bg-purple-950/40 border-purple-500/50 text-purple-200 shadow-sm'
                  : 'bg-slate-950/40 border-slate-800 text-slate-400'
              }`}
            >
              <Icon className={`w-4 h-4 mx-auto mb-1 ${isExecuted ? 'text-purple-400' : 'text-slate-400'}`} />
              <div className="text-[10px] font-mono font-semibold uppercase truncate">{node.name.replace('Agent', '')}</div>
              <div className="text-[9px] text-slate-400 truncate">{node.label}</div>
              {isExecuted && (
                <span className="inline-block mt-1 text-[9px] font-mono text-emerald-400 font-bold">
                  ✓ DONE
                </span>
              )}
            </div>
          );
        })}
      </div>

      {/* Human Approval Required Gate (Consequential Action Safeguard) */}
      {workflowState?.requires_human_approval && workflowState.approval_request && (
        <div className="bg-rose-950/30 border-2 border-rose-500/60 rounded-xl p-4 space-y-3">
          <div className="flex items-center space-x-2 text-rose-400">
            <Lock className="w-5 h-5 shrink-0" />
            <h3 className="font-mono font-bold text-sm uppercase tracking-wide">
              Chief Engineer Safety Authorization Required
            </h3>
          </div>
          <p className="text-xs text-rose-200 leading-relaxed">
            <strong>Critical Consequence Flagged:</strong> {workflowState.approval_request.rationale}
          </p>
          <div className="flex items-center justify-between text-xs font-mono text-rose-300 bg-rose-950/50 p-2.5 rounded border border-rose-500/30 flex-wrap gap-2">
            <span>Action: {workflowState.approval_request.action_type}</span>
            <span>Target Asset: Engine #{workflowState.engine_id}</span>
            <span>Cost Exposure: ${workflowState.estimated_downtime_cost.toLocaleString()}</span>
            <span>
              Status:{' '}
              {workflowState.approval_request.is_approved
                ? 'AUTHORIZED'
                : workflowState.workflow_status === 'ACTION_REJECTED'
                ? 'REJECTED'
                : 'PENDING SIGN-OFF'}
            </span>
          </div>

          {!workflowState.approval_request.is_approved &&
            workflowState.workflow_status !== 'ACTION_REJECTED' && (
              <div className="space-y-2 pt-1">
                <input
                  type="text"
                  value={approvalComment}
                  onChange={(e) => setApprovalComment(e.target.value)}
                  placeholder="Enter approval/rejection authorization comments..."
                  className="w-full bg-slate-950 border border-slate-700 rounded px-3 py-1.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-rose-400"
                />
                <div className="flex justify-end space-x-2">
                  <button
                    onClick={() => handleApproval(false)}
                    className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-rose-300 border border-slate-700"
                  >
                    Reject Grounding
                  </button>
                  <button
                    onClick={() => handleApproval(true)}
                    className="px-4 py-1.5 rounded-lg text-xs font-semibold bg-rose-600 hover:bg-rose-500 text-white shadow-md shadow-rose-600/30"
                  >
                    Authorize Engine Grounding
                  </button>
                </div>
              </div>
            )}
        </div>
      )}

      {/* Execution Traces & Agent Inspector */}
      {workflowState && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Step Traces List */}
          <div className="space-y-2">
            <span className="text-xs font-mono font-semibold text-slate-300 uppercase tracking-wider block">
              Multi-Agent Step Traces ({workflowState.execution_traces.length} Steps)
            </span>
            <div className="space-y-1.5 max-h-56 overflow-y-auto pr-1">
              {workflowState.execution_traces.map((trace) => {
                const isSelected = selectedTrace?.step_id === trace.step_id;
                return (
                  <div
                    key={trace.step_id}
                    onClick={() => setSelectedTrace(trace)}
                    className={`p-2.5 rounded-lg border text-xs cursor-pointer transition-colors flex items-center justify-between ${
                      isSelected
                        ? 'bg-purple-900/30 border-purple-500/80 text-white'
                        : 'bg-slate-950/60 border-slate-800 text-slate-300 hover:bg-slate-800/40'
                    }`}
                  >
                    <div className="flex items-center space-x-2 truncate">
                      <span className="font-mono text-purple-400 font-bold">#{trace.step_id}</span>
                      <span className="font-semibold">{trace.agent_name}</span>
                      <span className="text-[10px] text-slate-400 font-mono">[{trace.action_type}]</span>
                    </div>
                    <ChevronRight className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                  </div>
                );
              })}
            </div>
          </div>

          {/* Detailed Inspector */}
          <div className="bg-slate-950/70 border border-slate-800 rounded-lg p-3.5 text-xs space-y-2.5">
            <span className="font-mono text-slate-400 text-[11px] block uppercase font-semibold">
              Step Inspector {selectedTrace ? `– #${selectedTrace.step_id} ${selectedTrace.agent_name}` : ''}
            </span>
            {selectedTrace ? (
              <div className="space-y-2 font-mono text-[11px]">
                <div>
                  <span className="text-purple-400 font-bold">Agent Thought:</span>
                  <p className="text-slate-200 mt-0.5">{selectedTrace.thought}</p>
                </div>
                {selectedTrace.tool_name && (
                  <div>
                    <span className="text-cyan-400 font-bold">Invoked Tool:</span>
                    <p className="text-slate-300 mt-0.5">{selectedTrace.tool_name}</p>
                  </div>
                )}
                {selectedTrace.tool_output && (
                  <div>
                    <span className="text-emerald-400 font-bold">Tool Output Result:</span>
                    <pre className="bg-slate-900 p-2 rounded text-[10px] text-slate-300 overflow-x-auto max-h-28 mt-0.5">
                      {JSON.stringify(selectedTrace.tool_output, null, 2)}
                    </pre>
                  </div>
                )}
              </div>
            ) : (
              <p className="text-slate-400 text-xs">Select a step trace to inspect agent reasoning and tool I/O.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

