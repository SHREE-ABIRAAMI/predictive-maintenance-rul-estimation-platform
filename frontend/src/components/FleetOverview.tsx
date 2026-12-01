import React from 'react';
import { FleetSummary } from '../types';
import { AlertTriangle, CheckCircle2, DollarSign, Clock, ShieldAlert, Cpu } from 'lucide-react';

interface FleetOverviewProps {
  summary: FleetSummary | null;
  selectedRisk: string | null;
  onSelectRisk: (risk: string | null) => void;
}

export const FleetOverview: React.FC<FleetOverviewProps> = ({
  summary,
  selectedRisk,
  onSelectRisk
}) => {
  if (!summary) return null;

  const kpis = [
    {
      title: 'Monitored Engines',
      value: summary.total_engines,
      subtitle: 'Turbofan Fleet FD001',
      icon: Cpu,
      color: 'text-cyan-400',
      bg: 'bg-cyan-500/10 border-cyan-500/20',
    },
    {
      title: 'Critical Failure Risk',
      value: summary.critical_engines_count,
      subtitle: 'RUL ≤ 25 Cycles',
      icon: ShieldAlert,
      color: 'text-rose-400',
      bg: 'bg-rose-500/10 border-rose-500/20',
      filter: 'CRITICAL',
    },
    {
      title: 'High Risk Watch',
      value: summary.high_risk_engines_count,
      subtitle: 'RUL 26 - 50 Cycles',
      icon: AlertTriangle,
      color: 'text-amber-400',
      bg: 'bg-amber-500/10 border-amber-500/20',
      filter: 'HIGH',
    },
    {
      title: 'Average Fleet Health',
      value: `${summary.average_fleet_health}%`,
      subtitle: 'Multi-Sensor Health Index',
      icon: CheckCircle2,
      color: 'text-emerald-400',
      bg: 'bg-emerald-500/10 border-emerald-500/20',
    },
    {
      title: 'Downtime Risk Exposure',
      value: `$${(summary.total_estimated_downtime_risk / 1000).toFixed(1)}k`,
      subtitle: 'Expected Unplanned Outage Cost',
      icon: DollarSign,
      color: 'text-purple-400',
      bg: 'bg-purple-500/10 border-purple-500/20',
    },
  ];

  const riskOrder = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'HEALTHY'];
  const riskColors: Record<string, string> = {
    CRITICAL: 'bg-rose-500 text-rose-100 border-rose-600',
    HIGH: 'bg-amber-500 text-amber-100 border-amber-600',
    MEDIUM: 'bg-yellow-500 text-yellow-100 border-yellow-600',
    LOW: 'bg-blue-500 text-blue-100 border-blue-600',
    HEALTHY: 'bg-emerald-500 text-emerald-100 border-emerald-600',
  };

  return (
    <div className="space-y-4">
      {/* KPI Cards Grid */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        {kpis.map((kpi, idx) => {
          const Icon = kpi.icon;
          const isSelected = kpi.filter && selectedRisk === kpi.filter;
          return (
            <div
              key={idx}
              onClick={() => kpi.filter && onSelectRisk(isSelected ? null : kpi.filter)}
              className={`p-4 rounded-xl border ${kpi.bg} ${
                kpi.filter ? 'cursor-pointer hover:scale-[1.02] transition-transform' : ''
              } ${isSelected ? 'ring-2 ring-cyan-400' : ''}`}
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-400">{kpi.title}</span>
                <Icon className={`w-4 h-4 ${kpi.color}`} />
              </div>
              <div className="mt-2 flex items-baseline space-x-2">
                <span className="text-2xl font-bold font-mono tracking-tight text-white">
                  {kpi.value}
                </span>
              </div>
              <p className="mt-1 text-[11px] text-slate-400 truncate">{kpi.subtitle}</p>
            </div>
          );
        })}
      </div>

      {/* Risk Distribution Breakdown Bar */}
      <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800">
        <div className="flex items-center justify-between mb-2">
          <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider font-mono">
            Fleet Risk Classification Distribution
          </span>
          {selectedRisk && (
            <button
              onClick={() => onSelectRisk(null)}
              className="text-xs text-cyan-400 hover:underline"
            >
              Clear Filter ({selectedRisk})
            </button>
          )}
        </div>
        <div className="flex h-3 w-full rounded-full overflow-hidden bg-slate-800">
          {riskOrder.map((risk) => {
            const count = summary.health_distribution[risk as keyof typeof summary.health_distribution] || 0;
            const pct = (count / Math.max(1, summary.total_engines)) * 100;
            if (pct === 0) return null;
            return (
              <div
                key={risk}
                style={{ width: `${pct}%` }}
                title={`${risk}: ${count} engines (${pct.toFixed(1)}%)`}
                onClick={() => onSelectRisk(selectedRisk === risk ? null : risk)}
                className={`cursor-pointer transition-opacity hover:opacity-80 ${riskColors[risk]}`}
              />
            );
          })}
        </div>
        <div className="flex flex-wrap gap-4 mt-3 text-xs">
          {riskOrder.map((risk) => {
            const count = summary.health_distribution[risk as keyof typeof summary.health_distribution] || 0;
            return (
              <button
                key={risk}
                onClick={() => onSelectRisk(selectedRisk === risk ? null : risk)}
                className={`flex items-center space-x-1.5 transition-colors ${
                  selectedRisk === risk ? 'text-white font-bold' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <span className={`w-2.5 h-2.5 rounded-full ${riskColors[risk].split(' ')[0]}`} />
                <span>{risk}:</span>
                <span className="font-mono text-slate-200">{count}</span>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
};

