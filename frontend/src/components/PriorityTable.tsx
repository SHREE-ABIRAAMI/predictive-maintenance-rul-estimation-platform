import React from 'react';
import { PriorityItem } from '../types';
import { AlertTriangle, Clock, DollarSign, ChevronRight } from 'lucide-react';

interface PriorityTableProps {
  priorities: PriorityItem[];
  selectedEngineId: number;
  onSelectEngine: (engineId: number) => void;
}

export const PriorityTable: React.FC<PriorityTableProps> = ({
  priorities,
  selectedEngineId,
  onSelectEngine,
}) => {
  const getRiskBadge = (risk: string) => {
    switch (risk) {
      case 'CRITICAL':
        return 'bg-rose-500/10 text-rose-400 border-rose-500/30';
      case 'HIGH':
        return 'bg-amber-500/10 text-amber-400 border-amber-500/30';
      case 'MEDIUM':
        return 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30';
      case 'LOW':
        return 'bg-blue-500/10 text-blue-400 border-blue-500/30';
      default:
        return 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30';
    }
  };

  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-sm font-semibold text-white font-mono uppercase tracking-wider">
            Prioritized Maintenance Queue
          </h2>
          <p className="text-xs text-slate-400">
            Ranked by RUL Urgency, Anomaly Severity, and Projected Downtime Cost Impact
          </p>
        </div>
        <span className="text-xs font-mono text-cyan-400 bg-cyan-500/10 px-2 py-1 rounded border border-cyan-500/20">
          {priorities.length} Queued Assets
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-800 text-slate-400 font-mono">
              <th className="py-2.5 px-3">Rank</th>
              <th className="py-2.5 px-3">Engine</th>
              <th className="py-2.5 px-3">Risk Level</th>
              <th className="py-2.5 px-3">Priority Score</th>
              <th className="py-2.5 px-3">Predicted RUL</th>
              <th className="py-2.5 px-3">Downtime Exposure</th>
              <th className="py-2.5 px-3">Diagnostic Rationale</th>
              <th className="py-2.5 px-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {priorities.map((item) => {
              const isSelected = item.engine_id === selectedEngineId;
              return (
                <tr
                  key={item.engine_id}
                  onClick={() => onSelectEngine(item.engine_id)}
                  className={`cursor-pointer transition-colors hover:bg-slate-800/40 ${
                    isSelected ? 'bg-cyan-500/10 border-l-2 border-cyan-500' : ''
                  }`}
                >
                  <td className="py-3 px-3 font-mono font-bold text-slate-300">
                    #{item.rank}
                  </td>
                  <td className="py-3 px-3 font-mono font-semibold text-white">
                    Engine {item.engine_id}
                    <span className="block text-[10px] text-slate-400 font-normal">
                      Cycle {item.current_cycle}
                    </span>
                  </td>
                  <td className="py-3 px-3">
                    <span
                      className={`px-2 py-0.5 rounded text-[11px] font-semibold border ${getRiskBadge(
                        item.risk_level
                      )}`}
                    >
                      {item.risk_level}
                    </span>
                  </td>
                  <td className="py-3 px-3">
                    <div className="flex items-center space-x-2">
                      <span className="font-mono font-bold text-slate-200">
                        {item.priority_score}
                      </span>
                      <div className="w-16 h-1.5 rounded-full bg-slate-800 overflow-hidden">
                        <div
                          className={`h-full ${
                            item.priority_score > 70
                              ? 'bg-rose-500'
                              : item.priority_score > 40
                              ? 'bg-amber-500'
                              : 'bg-emerald-500'
                          }`}
                          style={{ width: `${item.priority_score}%` }}
                        />
                      </div>
                    </div>
                  </td>
                  <td className="py-3 px-3 font-mono text-cyan-400 font-bold">
                    {item.predicted_rul} cycles
                  </td>
                  <td className="py-3 px-3 font-mono text-slate-300">
                    ${item.estimated_downtime_cost.toLocaleString()}
                  </td>
                  <td className="py-3 px-3 text-slate-400 max-w-xs truncate">
                    {item.urgency_reason}
                  </td>
                  <td className="py-3 px-3 text-right">
                    <button className="text-cyan-400 hover:text-cyan-300 font-medium flex items-center justify-end space-x-1 ml-auto">
                      <span>Inspect</span>
                      <ChevronRight className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};

