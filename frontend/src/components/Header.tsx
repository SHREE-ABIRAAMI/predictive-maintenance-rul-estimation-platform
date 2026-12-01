import React from 'react';
import { Activity, ShieldAlert, Cpu, Wrench, RefreshCw, Database } from 'lucide-react';

interface HeaderProps {
  onRefresh: () => void;
  onValidateData: () => void;
  onTrainModel: (algorithm: string) => void;
  isLoading: boolean;
  currentUser?: { username: string; full_name: string; role: string } | null;
}

export const Header: React.FC<HeaderProps> = ({
  onRefresh,
  onValidateData,
  onTrainModel,
  isLoading,
  currentUser,
}) => {
  return (
    <header className="border-b border-slate-800 bg-[#0f172a]/80 backdrop-blur-md sticky top-0 z-50 px-6 py-4">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
        {/* Brand */}
        <div className="flex items-center space-x-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-tr from-cyan-600 to-blue-500 shadow-lg shadow-cyan-500/20">
            <Activity className="w-6 h-6 text-white" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-xl font-bold tracking-tight text-white font-mono">
                PREDICT<span className="text-cyan-400">MAINT</span>
              </h1>
              <span className="text-xs px-2 py-0.5 rounded-full bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 font-mono">
                ENTERPRISE AI · PHASE 7
              </span>
              {currentUser && (
                <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-300 border border-emerald-500/30 font-mono">
                  {currentUser.role}
                </span>
              )}
            </div>
            <p className="text-xs text-slate-400">
              Turbofan RUL Estimation & Degradation Platform (NASA C-MAPSS)
            </p>
          </div>
        </div>

        {/* Global Action Toolbar */}
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            onClick={onValidateData}
            disabled={isLoading}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 transition-colors shadow-sm"
          >
            <Database className="w-3.5 h-3.5 text-cyan-400" />
            <span>Validate C-MAPSS</span>
          </button>

          <button
            onClick={() => onTrainModel('RandomForest')}
            disabled={isLoading}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 transition-colors shadow-sm"
          >
            <Cpu className="w-3.5 h-3.5 text-blue-400" />
            <span>Train Random Forest</span>
          </button>

          <button
            onClick={() => onTrainModel('XGBoost')}
            disabled={isLoading}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 transition-colors shadow-sm"
          >
            <Cpu className="w-3.5 h-3.5 text-amber-400" />
            <span>Train XGBoost</span>
          </button>

          <button
            onClick={onRefresh}
            disabled={isLoading}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-cyan-600 hover:bg-cyan-500 text-white transition-colors shadow-md shadow-cyan-600/20"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            <span>Sync Fleet</span>
          </button>
        </div>
      </div>
    </header>
  );
};

